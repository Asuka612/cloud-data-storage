from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """Khung phản hồi chung cho các danh sách có phân trang."""
    total: int
    skip: int
    limit: int
    items: list[T]


class MessageResponse(BaseModel):
    message: str
