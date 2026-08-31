from __future__ import annotations


def test_read_root(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "NE Bot API is running"}


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_message_success(client):
    payload = {
        "message_id": "msg-100",
        "session_id": "session-100",
        "content": "Hola, como puedo ayudarte hoy?",
        "timestamp": "2023-06-15T14:30:00Z",
        "sender": "system",
    }

    response = client.post("/api/messages", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "success"
    data = body["data"]
    assert data["message_id"] == "msg-100"
    assert data["metadata"]["word_count"] == 5


def test_create_message_invalid_sender_returns_structured_error(client):
    payload = {
        "message_id": "msg-101",
        "session_id": "session-100",
        "content": "hola",
        "timestamp": "2023-06-15T14:30:00Z",
        "sender": "bot",
    }

    response = client.post("/api/messages", json=payload)

    assert response.status_code == 422
    body = response.json()
    assert body["status"] == "error"
    assert body["error"]["code"] == "INVALID_FORMAT"


def test_create_duplicate_message_returns_422(client):
    payload = {
        "message_id": "msg-102",
        "session_id": "session-100",
        "content": "hola",
        "timestamp": "2023-06-15T14:30:00Z",
        "sender": "user",
    }

    first = client.post("/api/messages", json=payload)
    assert first.status_code == 201

    second = client.post("/api/messages", json=payload)

    assert second.status_code == 422
    assert second.json()["error"]["code"] == "INVALID_FORMAT"


def test_create_message_blocked_content_returns_422(client):
    payload = {
        "message_id": "msg-103",
        "session_id": "session-100",
        "content": "esto es spam",
        "timestamp": "2023-06-15T14:30:00Z",
        "sender": "user",
    }

    response = client.post("/api/messages", json=payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_FORMAT"


def test_list_messages_with_pagination_and_sender_filter(client):
    for i in range(3):
        client.post(
            "/api/messages",
            json={
                "message_id": f"msg-20{i}",
                "session_id": "session-200",
                "content": f"mensaje {i}",
                "timestamp": "2023-06-15T14:30:00Z",
                "sender": "user" if i % 2 == 0 else "system",
            },
        )

    response = client.get("/api/messages/session-200", params={"limit": 2, "offset": 0})

    assert response.status_code == 200
    page = response.json()["data"]
    assert len(page["items"]) == 2
    assert page["total"] == 3
    assert page["limit"] == 2
    assert page["offset"] == 0

    filtered = client.get("/api/messages/session-200", params={"sender": "system"})

    assert filtered.status_code == 200
    filtered_page = filtered.json()["data"]
    assert filtered_page["total"] == 1
    assert all(item["sender"] == "system" for item in filtered_page["items"])


def test_search_messages_by_content(client):
    client.post(
        "/api/messages",
        json={
            "message_id": "msg-300",
            "session_id": "session-300",
            "content": "Hola, necesito ayuda con mi pedido",
            "timestamp": "2023-06-15T14:30:00Z",
            "sender": "user",
        },
    )
    client.post(
        "/api/messages",
        json={
            "message_id": "msg-301",
            "session_id": "session-300",
            "content": "Buenos días",
            "timestamp": "2023-06-15T14:30:00Z",
            "sender": "user",
        },
    )

    response = client.get("/api/messages/session-300/search", params={"q": "ayuda"})

    assert response.status_code == 200
    page = response.json()["data"]
    assert page["total"] == 1
    assert len(page["items"]) == 1
    assert page["items"][0]["message_id"] == "msg-300"


def test_search_messages_requires_non_empty_query(client):
    response = client.get("/api/messages/session-300/search", params={"q": ""})

    assert response.status_code == 400


def test_search_messages_does_not_match_other_sessions(client):
    client.post(
        "/api/messages",
        json={
            "message_id": "msg-302",
            "session_id": "session-301",
            "content": "necesito ayuda urgente",
            "timestamp": "2023-06-15T14:30:00Z",
            "sender": "user",
        },
    )

    response = client.get("/api/messages/session-300/search", params={"q": "ayuda"})

    assert response.status_code == 200
    page = response.json()["data"]
    assert page["items"] == []
    assert page["total"] == 0
