from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy.exc import IntegrityError

from app.messages.models import MessageModel
from app.messages.repository import MessageRepository
from app.messages.schemas import MessageCreate, MessagePagination
from app.core.error_model import RulesValidationError

BLOCKED_WORDS = {"spam", "hack", "abuso", "ofensa"}


class MessageService:
    def __init__(self, repository: MessageRepository):
        self.repository = repository

    def validate_message(self, payload: MessageCreate) -> None:
        """
        Validates the message payload against business rules.

        Raises:
            RulesValidationError: If the message violates business rules.
        """

        if not payload.content.strip():
            raise RulesValidationError("El contenido del mensaje no puede estar vacío")

        normalized = payload.content.lower()
        if any(word in normalized for word in BLOCKED_WORDS):
            raise RulesValidationError("Contenido inapropiado detectado")

        if payload.sender not in {"user", "system"}:
            raise RulesValidationError(
                "El campo 'sender' debe ser 'user' o 'system'"
            )

    async def create(self, payload: MessageCreate) -> MessageModel:
        """
        Validate, process, and persist a message.

        Raises:
            RulesValidationError: If the message violates business rules.
        """

        self.validate_message(payload)

        if await self.repository.exists_message_id(payload.message_id):
            raise RulesValidationError("El message_id ya existe")

        now = datetime.now(timezone.utc)
        processed_content = payload.content.strip()

        message = MessageModel(
            message_id=payload.message_id,
            session_id=payload.session_id,
            content=processed_content,
            timestamp=payload.timestamp,
            sender=payload.sender,
            word_count=len(processed_content.split()),
            character_count=len(processed_content),
            processed_at=now,
            is_approved=True,
        )

        try:
            return await self.repository.create(message)
        except IntegrityError as exc:
            raise RulesValidationError("El message_id ya existe") from exc

    

    async def list_messages(self, session_id: str, pagination: MessagePagination) -> tuple[list[MessageModel], int]:
        """
        Lists messages for a given session with pagination."""
        return await self.repository.list_by_session(session_id=session_id, pagination=pagination)

    async def search_messages(
        self,
        session_id: str,
        query_text: str,
        pagination: MessagePagination,
    ) -> tuple[list[MessageModel], int]:
        """
        Allows searching messages by its content within a session.
        """
        
        if not query_text.strip():
            raise RulesValidationError("El parámetro de búsqueda 'q' no puede estar vacío")

        return await self.repository.search(
            session_id=session_id,
            query_text=query_text.strip(),
            pagination=pagination,
        )
