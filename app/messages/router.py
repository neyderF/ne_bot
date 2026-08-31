from __future__ import annotations

from fastapi import APIRouter, Request, Depends, Query, status

from app.messages.dependencies import get_message_service
from app.messages.schemas import MessageCreate, MessagePage, MessagePagination, MessageResponse, ApiResponse
from app.messages.service import MessageService
from app.core.rate_limiter import limiter
from app.core.security import authenticate
from app.messages.mappers import to_page, to_response

router = APIRouter(prefix="/messages", tags=["messages"],  dependencies=[Depends(authenticate)],)


@router.post("", 
    response_model=ApiResponse[MessageResponse], 
    status_code=status.HTTP_201_CREATED
)
@limiter.limit("60/minute")
async def create_message(request: Request, payload: MessageCreate, service: MessageService = Depends(get_message_service)):
    message = await service.create(payload)
    return ApiResponse(data=to_response(message))


@router.get(
    "/{session_id}/search", 
    response_model=ApiResponse[MessagePage],
    summary="Search messages by its content in a session",
)
@limiter.limit("600/minute")
async def search_messages(
    request: Request,
    session_id: str,
    q: str = Query(..., min_length=1),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    sender: str | None = Query(default=None),
    service: MessageService = Depends(get_message_service),
):
    pagination = MessagePagination(limit=limit, offset=offset, sender=sender)
    messages, total = await service.search_messages(session_id=session_id, query_text=q, pagination=pagination)
    return ApiResponse(data=to_page(messages, total=total, limit=limit, offset=offset))


@router.get(
    "/{session_id}", 
    response_model=ApiResponse[MessagePage],
    summary="Get all paginated messages by session"
)
@limiter.limit("60/minute")
async def list_messages(
    request: Request,
    session_id: str,
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    sender: str | None = Query(default=None),
    service: MessageService = Depends(get_message_service),
):
    pagination = MessagePagination(limit=limit, offset=offset, sender=sender)
    messages, total = await service.list_messages(session_id=session_id, pagination=pagination)
    return ApiResponse(data=to_page(messages, total=total, limit=limit, offset=offset))
