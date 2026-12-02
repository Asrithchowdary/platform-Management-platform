from typing import Any

from pydantic import BaseModel


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail


class MessageResponse(BaseModel):
    message: str

def strip_required(value: str | None) -> str | None:
    """Trim surrounding whitespace and reject blank strings."""
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("must not be blank")
    return cleaned
