from __future__ import annotations

from datetime import datetime, timezone

from app.messages.mappers import to_page, to_response
from app.messages.models import MessageModel
from app.messages.schemas import MessagePage, MessageResponse


def make_message(**overrides):
    data = dict(
        message_id="msg-1",
        session_id="session-1",
        content="hola mundo",
        timestamp=datetime.now(timezone.utc),
        sender="user",
        word_count=2,
        character_count=10,
        processed_at=datetime.now(timezone.utc),
    )
    data.update(overrides)
    return MessageModel(**data)


def test_to_response_returns_message_response_instance():
    message = make_message()

    response = to_response(message)

    assert isinstance(response, MessageResponse)


def test_to_response_maps_top_level_fields():
    message = make_message(
        message_id="msg-42",
        session_id="session-42",
        content="contenido de prueba",
        sender="system",
    )

    response = to_response(message)

    assert response.message_id == "msg-42"
    assert response.session_id == "session-42"
    assert response.content == "contenido de prueba"
    assert response.sender == "system"
    assert response.timestamp == message.timestamp


def test_to_response_maps_metadata_fields():
    message = make_message(word_count=5, character_count=32)

    response = to_response(message)

    assert response.metadata.word_count == 5
    assert response.metadata.character_count == 32
    assert response.metadata.processed_at == message.processed_at


def test_to_page_returns_message_page_instance():
    page = to_page([make_message()], total=1, limit=10, offset=0)

    assert isinstance(page, MessagePage)
    assert len(page.items) == 1
    assert isinstance(page.items[0], MessageResponse)


def test_to_page_maps_total_limit_and_offset():
    page = to_page([], total=42, limit=5, offset=10)

    assert page.items == []
    assert page.total == 42
    assert page.limit == 5
    assert page.offset == 10
