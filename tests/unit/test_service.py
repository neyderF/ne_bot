from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.exc import IntegrityError

from app.messages.repository import MessageRepository
from app.messages.schemas import MessageCreate, MessagePagination
from app.messages.service import MessageService


def make_payload(**overrides):
    data = {
        "message_id": "msg-1",
        "session_id": "session-1",
        "content": "Hola mundo",
        "timestamp": datetime.now(timezone.utc),
        "sender": "user",
    }
    data.update(overrides)
    return MessageCreate(**data)


def make_service():
    repository = AsyncMock(spec=MessageRepository)
    repository.exists_message_id.return_value = False
    repository.create.side_effect = lambda message: message
    return MessageService(repository), repository


async def test_create_message_computes_metadata_and_delegates_to_repository():
    service, repository = make_service()

    message = await service.create(make_payload(content="Hola mundo"))

    assert message.word_count == 2
    assert message.character_count == 10
    repository.exists_message_id.assert_awaited_once_with("msg-1")
    repository.create.assert_awaited_once()


async def test_create_message_empty_content_raises_without_touching_repository():
    service, repository = make_service()

    with pytest.raises(ValueError):
        await service.create(make_payload(content="   "))

    repository.exists_message_id.assert_not_awaited()
    repository.create.assert_not_awaited()


async def test_create_message_blocked_word_raises_without_touching_repository():
    service, repository = make_service()

    with pytest.raises(ValueError):
        await service.create(make_payload(content="esto es spam"))

    repository.create.assert_not_awaited()


async def test_create_duplicate_message_id_raises_when_repository_reports_exists():
    service, repository = make_service()
    repository.exists_message_id.return_value = True

    with pytest.raises(ValueError):
        await service.create(make_payload())

    repository.create.assert_not_awaited()


async def test_create_message_converts_integrity_error_race_condition():
    service, repository = make_service()
    repository.create.side_effect = IntegrityError("stmt", {}, Exception("dup"))

    with pytest.raises(ValueError):
        await service.create(make_payload())


async def test_list_messages_delegates_to_repository():
    service, repository = make_service()
    repository.list_by_session.return_value = (["fake-message"], 1)
    pagination = MessagePagination(sender="system")

    result = await service.list_messages(session_id="session-1", pagination=pagination)

    assert result == (["fake-message"], 1)
    repository.list_by_session.assert_awaited_once_with(session_id="session-1", pagination=pagination)


async def test_search_messages_delegates_to_repository():
    service, repository = make_service()
    repository.search.return_value = (["fake-message"], 1)
    pagination = MessagePagination()

    result = await service.search_messages(session_id="session-1", query_text="ayuda", pagination=pagination)

    assert result == (["fake-message"], 1)
    repository.search.assert_awaited_once_with(session_id="session-1", query_text="ayuda", pagination=pagination)


async def test_search_messages_empty_query_raises_without_touching_repository():
    service, repository = make_service()

    with pytest.raises(ValueError):
        await service.search_messages(session_id="session-1", query_text="   ", pagination=MessagePagination())

    repository.search.assert_not_awaited()
