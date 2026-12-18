"""Ensure pytest always runs offline in mock mode even when backend/.env uses LocalStack."""

import os

os.environ["DATA_SOURCE"] = "mock"
os.environ["DYNAMODB_ENDPOINT_URL"] = ""
os.environ["S3_ENDPOINT_URL"] = ""
os.environ["S3_BUCKET_NAME"] = ""

from app.core.config import get_settings

get_settings.cache_clear()
