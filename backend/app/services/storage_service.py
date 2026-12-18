"""Amazon S3 storage service with pre-signed URLs and upload validation.

Beginner note:
- In production (when S3_BUCKET_NAME is configured and DATA_SOURCE="dynamodb"),
  asset images are uploaded directly to private S3 buckets using short-lived
  pre-signed PUT URLs and viewed via short-lived pre-signed GET URLs.
- Only the `image_s3_key` (e.g. "assets/ast-001/9f8a2c.jpg") is stored in DynamoDB.
- In local mock mode (DATA_SOURCE="mock" or empty S3_BUCKET_NAME), the exact
  same pre-signed URL contract routes to a local mock storage endpoint so no
  AWS credentials are required for local testing.
"""

from pathlib import Path
from uuid import uuid4

import boto3
from botocore.config import Config as BotoConfig
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import Settings
from app.core.exceptions import AppError, NotFoundError, StorageError
from app.db.mock_store import mock_store

_EXT_TO_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


def _detect_image_mime(data: bytes) -> str | None:
    """Validate actual binary magic bytes so spoofed extensions are rejected."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


class StorageService:
    """Handles S3 pre-signed URL generation, image validation, and retrieval."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def use_s3(self) -> bool:
        return self.settings.data_source == "dynamodb" and bool(self.settings.s3_bucket_name)

    def _s3_client(self):
        cfg_kwargs: dict = {
            "signature_version": "s3v4",
            "retries": {"max_attempts": 3},
        }
        if self.settings.s3_endpoint_url:
            cfg_kwargs["s3"] = {"addressing_style": "path"}

        client_kwargs: dict = {
            "region_name": self.settings.aws_region,
            "config": BotoConfig(**cfg_kwargs),
        }
        if self.settings.s3_endpoint_url:
            client_kwargs["endpoint_url"] = self.settings.s3_endpoint_url
            client_kwargs["aws_access_key_id"] = (
                self.settings.aws_access_key_id or "test"
            )
            client_kwargs["aws_secret_access_key"] = (
                self.settings.aws_secret_access_key or "test"
            )
        return boto3.client("s3", **client_kwargs)

    def validate_upload_metadata(
        self, filename: str, content_type: str, file_size_bytes: int
    ) -> str:
        """Verify extension, MIME type, and byte limit before issuing an upload URL."""
        normalized_mime = content_type.strip().lower()
        if normalized_mime not in self.settings.allowed_image_type_list:
            raise AppError(
                f"Unsupported image type '{content_type}'. Allowed: JPEG, PNG, WebP.",
                code="INVALID_FILE_TYPE",
                status_code=400,
            )

        ext = Path(filename).suffix.lower()
        if ext not in _EXT_TO_MIME or _EXT_TO_MIME[ext] != normalized_mime:
            raise AppError(
                "File extension must match the declared image content type (.jpg, .png, .webp).",
                code="INVALID_FILE_EXTENSION",
                status_code=400,
            )

        if file_size_bytes <= 0 or file_size_bytes > self.settings.max_upload_size_bytes:
            max_mb = self.settings.max_upload_size_bytes // (1024 * 1024)
            raise AppError(
                f"Image size must be between 1 byte and {max_mb} MB.",
                code="FILE_TOO_LARGE",
                status_code=400,
            )
        return ext

    def validate_image_bytes(self, data: bytes, expected_key: str) -> str:
        """Validate uploaded bytes size and magic signature."""
        if len(data) == 0 or len(data) > self.settings.max_upload_size_bytes:
            max_mb = self.settings.max_upload_size_bytes // (1024 * 1024)
            raise AppError(
                f"Image payload exceeds allowed size ({max_mb} MB).",
                code="FILE_TOO_LARGE",
                status_code=400,
            )

        detected_mime = _detect_image_mime(data)
        ext = Path(expected_key).suffix.lower()
        if not detected_mime or _EXT_TO_MIME.get(ext) != detected_mime:
            raise AppError(
                "Uploaded file bytes do not match a valid JPEG, PNG, or WebP image.",
                code="INVALID_FILE_CONTENT",
                status_code=400,
            )
        return detected_mime

    def build_asset_object_key(self, asset_id: str, ext: str) -> str:
        """Generate a clean, collision-free S3 key scoped to the asset."""
        return f"assets/{asset_id}/{uuid4().hex}{ext}"

    def create_presigned_upload(
        self,
        asset_id: str,
        filename: str,
        content_type: str,
        file_size_bytes: int,
        base_api_url: str,
    ) -> dict:
        """Issue a pre-signed PUT URL (real S3 or local mock endpoint)."""
        ext = self.validate_upload_metadata(filename, content_type, file_size_bytes)
        object_key = self.build_asset_object_key(asset_id, ext)
        expires = self.settings.s3_presigned_expiry_seconds

        if not self.use_s3:
            mock_url = (
                f"{base_api_url.rstrip('/')}{self.settings.api_v1_prefix}"
                f"/assets/{asset_id}/image/mock-upload?object_key={object_key}"
            )
            return {
                "upload_url": mock_url,
                "object_key": object_key,
                "method": "PUT",
                "expires_in": expires,
                "storage_mode": "mock",
            }

        try:
            url = self._s3_client().generate_presigned_url(
                "put_object",
                Params={
                    "Bucket": self.settings.s3_bucket_name,
                    "Key": object_key,
                    "ContentType": content_type.strip().lower(),
                },
                ExpiresIn=expires,
            )
            return {
                "upload_url": url,
                "object_key": object_key,
                "method": "PUT",
                "expires_in": expires,
                "storage_mode": "s3",
            }
        except (ClientError, BotoCoreError) as exc:
            raise StorageError("Unable to generate S3 upload URL.") from exc

    def verify_object_exists(self, asset_id: str, object_key: str) -> None:
        """Confirm object belongs to the asset prefix and actually exists in storage."""
        expected_prefix = f"assets/{asset_id}/"
        if not object_key.startswith(expected_prefix) or ".." in object_key:
            raise AppError(
                "Invalid S3 object key for this asset.",
                code="INVALID_OBJECT_KEY",
                status_code=400,
            )

        if not self.use_s3:
            if not mock_store.get_media(object_key):
                raise NotFoundError("Uploaded asset image", object_key)
            return

        try:
            self._s3_client().head_object(
                Bucket=self.settings.s3_bucket_name,
                Key=object_key,
            )
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code in {"404", "NoSuchKey", "NotFound"}:
                raise NotFoundError("Uploaded asset image", object_key) from exc
            raise StorageError("Failed to verify image in Amazon S3.") from exc
        except BotoCoreError as exc:
            raise StorageError("Failed to verify image in Amazon S3.") from exc

    def get_view_url(self, asset_id: str, object_key: str | None) -> str | None:
        """Return a short-lived pre-signed GET URL (or mock endpoint) for an asset image."""
        if not object_key:
            return None

        if not self.use_s3:
            if not mock_store.get_media(object_key):
                return None
            return f"{self.settings.api_v1_prefix}/assets/{asset_id}/image/file"

        try:
            return self._s3_client().generate_presigned_url(
                "get_object",
                Params={"Bucket": self.settings.s3_bucket_name, "Key": object_key},
                ExpiresIn=self.settings.s3_presigned_expiry_seconds,
            )
        except (ClientError, BotoCoreError):
            return None

