from __future__ import annotations


def test_create_message_without_api_key_header_returns_401(unauthenticated_client):
    payload = {
        "message_id": "msg-500",
        "session_id": "session-500",
        "content": "hola",
        "timestamp": "2023-06-15T14:30:00Z",
        "sender": "user",
    }

    response = unauthenticated_client.post("/api/messages", json=payload)

    assert response.status_code == 401


def test_create_message_with_invalid_api_key_header_returns_401(unauthenticated_client):
    payload = {
        "message_id": "msg-501",
        "session_id": "session-500",
        "content": "hola",
        "timestamp": "2023-06-15T14:30:00Z",
        "sender": "user",
    }

    response = unauthenticated_client.post(
        "/api/messages", json=payload, headers={"X-API-Key": "clave-invalida"}
    )

    assert response.status_code == 401


def test_list_messages_without_api_key_header_returns_401(unauthenticated_client):
    response = unauthenticated_client.get("/api/messages/session-500")

    assert response.status_code == 401


def test_search_messages_without_api_key_header_returns_401(unauthenticated_client):
    response = unauthenticated_client.get(
        "/api/messages/session-500/search", params={"q": "hola"}
    )

    assert response.status_code == 401


def test_create_message_with_valid_api_key_header_succeeds(client):
    payload = {
        "message_id": "msg-502",
        "session_id": "session-500",
        "content": "hola",
        "timestamp": "2023-06-15T14:30:00Z",
        "sender": "user",
    }

    response = client.post("/api/messages", json=payload)

    assert response.status_code == 201
