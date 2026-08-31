from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.messages.dependencies import get_message_service


def test_unhandled_exception_returns_structured_500():
    class BrokenService:
        async def create(self, payload):
            raise RuntimeError("boom")

    app.dependency_overrides[get_message_service] = lambda: BrokenService()
    try:
        # raise_server_exceptions=False: queremos la respuesta 500 mapeada, no la excepción original.
        with TestClient(app, raise_server_exceptions=False, headers={"X-API-Key": settings.api_key}) as test_client:
            response = test_client.post(
                "/api/messages",
                json={
                    "message_id": "msg-999",
                    "session_id": "session-999",
                    "content": "hola",
                    "timestamp": "2023-06-15T14:30:00Z",
                    "sender": "user",
                },
            )
    finally:
        app.dependency_overrides.pop(get_message_service, None)

    assert response.status_code == 500
    body = response.json()
    assert body["status"] == "error"
    assert body["error"]["code"] == "INTERNAL_SERVER_ERROR"
