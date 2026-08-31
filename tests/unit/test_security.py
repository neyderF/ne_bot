from __future__ import annotations

import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.core.security import authenticate


async def test_authenticate_accepts_valid_api_key():
    result = await authenticate(api_key=settings.api_key)

    assert result is None


async def test_authenticate_rejects_invalid_api_key():
    with pytest.raises(HTTPException) as exc_info:
        await authenticate(api_key="clave-invalida")

    assert exc_info.value.status_code == 401


async def test_authenticate_rejects_empty_api_key():
    with pytest.raises(HTTPException) as exc_info:
        await authenticate(api_key="")

    assert exc_info.value.status_code == 401
