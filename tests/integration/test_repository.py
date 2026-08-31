from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.messages.models import MessageModel
from app.messages.repository import MessageRepository
from app.messages.schemas import MessagePagination


def make_message(**overrides):
    data = dict(
        message_id="msg-1",
        session_id="session-1",
        content="hola",
        timestamp=datetime.now(timezone.utc),
        sender="user",
        word_count=1,
        character_count=4,
        processed_at=datetime.now(timezone.utc),
    )
    data.update(overrides)
    return MessageModel(**data)


async def test_create_and_get_by_message_id(db_session):
    repo = MessageRepository(db_session)
    await repo.create(make_message())

    found = await repo.get_by_message_id("msg-1")

    assert found is not None
    assert found.session_id == "session-1"


async def test_get_by_message_id_returns_none_when_missing(db_session):
    repo = MessageRepository(db_session)

    assert await repo.get_by_message_id("missing") is None


async def test_exists_message_id(db_session):
    repo = MessageRepository(db_session)

    assert await repo.exists_message_id("missing") is False

    await repo.create(make_message())

    assert await repo.exists_message_id("msg-1") is True


async def test_create_duplicate_message_id_raises_integrity_error(db_session):
    repo = MessageRepository(db_session)
    await repo.create(make_message(message_id="msg-dup"))

    with pytest.raises(IntegrityError):
        await repo.create(make_message(message_id="msg-dup"))


async def test_list_by_session_pagination(db_session):
    repo = MessageRepository(db_session)
    for i in range(3):
        await repo.create(make_message(message_id=f"msg-{i}"))

    page1, total1 = await repo.list_by_session(session_id="session-1", pagination=MessagePagination(limit=2, offset=0))
    page2, total2 = await repo.list_by_session(session_id="session-1", pagination=MessagePagination(limit=2, offset=2))

    assert len(page1) == 2
    assert len(page2) == 1
    assert total1 == 3
    assert total2 == 3


async def test_search_finds_messages_by_content_case_insensitive(db_session):
    repo = MessageRepository(db_session)
    await repo.create(make_message(message_id="msg-1", content="Hola, necesito ayuda con mi pedido"))
    await repo.create(make_message(message_id="msg-2", content="Buenos días"))

    results, total = await repo.search(session_id="session-1", query_text="AYUDA", pagination=MessagePagination())

    assert len(results) == 1
    assert results[0].message_id == "msg-1"
    assert total == 1


async def test_search_only_matches_within_given_session(db_session):
    repo = MessageRepository(db_session)
    await repo.create(make_message(message_id="msg-1", session_id="session-1", sender="user", content="hola mundo"))
    await repo.create(make_message(message_id="msg-2", session_id="session-2", sender="system", content="hola de nuevo"))

    results, total = await repo.search(session_id="session-1", query_text="hola", pagination=MessagePagination())
    assert [item.message_id for item in results] == ["msg-1"]
    assert total == 1

    results, total = await repo.search(session_id="session-2", query_text="hola", pagination=MessagePagination(sender="system"))
    assert [item.message_id for item in results] == ["msg-2"]
    assert total == 1


async def test_search_treats_percent_literally(db_session):
    repo = MessageRepository(db_session)
    await repo.create(make_message(message_id="msg-1", content="descuento del 50% hoy"))
    await repo.create(make_message(message_id="msg-2", content="mensaje normal sin simbolos"))

    results, total = await repo.search(session_id="session-1", query_text="50%", pagination=MessagePagination())

    assert [item.message_id for item in results] == ["msg-1"]
    assert total == 1
