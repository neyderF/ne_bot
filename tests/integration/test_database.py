from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db


async def test_get_db_yields_an_async_session():
    generator = get_db()
    db = await generator.__anext__()

    assert isinstance(db, AsyncSession)

    await generator.aclose()
