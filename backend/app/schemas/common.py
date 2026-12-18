"""Shared Pydantic base models and response envelopes."""

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class UdaanSchema(BaseModel):
    """Base schema stripping accidental outer whitespace from string inputs."""

    model_config = ConfigDict(str_strip_whitespace=True)


class ListResponse(BaseModel, Generic[T]):
    """Consistent wrapper for list endpoints with total count metadata."""

    items: list[T]
    total: int
    data_source: str

