from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.messages.models import MessageModel
from app.messages.schemas import MessagePagination


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class MessageRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, message: MessageModel) -> MessageModel:
        self.session.add(message)
        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise
        await self.session.refresh(message)
        return message

    async def list_by_session(self, session_id: str, pagination: MessagePagination) -> tuple[list[MessageModel], int]:
        base_query = select(MessageModel).where(MessageModel.session_id == session_id)

        if pagination.sender is not None:
            base_query = base_query.where(MessageModel.sender == pagination.sender)

        total = await self._count(base_query)

        query = base_query.order_by(MessageModel.timestamp.desc()).offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(query)
        return list(result.scalars().all()), total

    async def _count(self, base_query) -> int:
        count_query = select(func.count()).select_from(base_query.subquery())
        result = await self.session.execute(count_query)
        return result.scalar_one()

    async def get_by_message_id(self, message_id: str) -> MessageModel | None:
        query = select(MessageModel).where(MessageModel.message_id == message_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def exists_message_id(self, message_id: str) -> bool:
        return await self.get_by_message_id(message_id) is not None

    async def search(
        self,
        session_id: str,
        query_text: str,
        pagination: MessagePagination,
    ) -> tuple[list[MessageModel], int]:
        pattern = f"%{_escape_like(query_text)}%"
        base_query = select(MessageModel).where(
            MessageModel.session_id == session_id,
            MessageModel.content.ilike(pattern, escape="\\"),
        )

        if pagination.sender is not None:
            base_query = base_query.where(MessageModel.sender == pagination.sender)

        total = await self._count(base_query)

        query = base_query.order_by(MessageModel.timestamp.desc()).offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(query)
        return list(result.scalars().all()), total
