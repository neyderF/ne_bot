from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

from typing import Generic, TypeVar

class MessageCreate(BaseModel):
    message_id: str = Field(..., min_length=1)
    session_id: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)
    timestamp: datetime
    sender: str = Field(..., min_length=1)

   
class MessageMetadata(BaseModel):
    word_count: int
    character_count: int
    processed_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    message_id: str
    session_id: str
    content: str
    timestamp: datetime
    sender: str
    metadata: MessageMetadata

    model_config = ConfigDict(from_attributes=True)


class MessagePagination(BaseModel):
    limit: int = 10
    offset: int = 0
    sender: str | None = None


class MessagePage(BaseModel):
    items: list[MessageResponse]
    total: int
    limit: int
    offset: int


class MessageError(BaseModel):
    status: str = "error"
    error: dict

T = TypeVar("T")

class ApiResponse(BaseModel, Generic[T]):
    status: str = "success"
    data: T
