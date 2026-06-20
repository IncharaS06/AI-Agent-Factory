import uuid


def unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4()}@example.com"


def auth_headers(client, prefix: str = "pattern-user") -> dict[str, str]:
    email = unique_email(prefix)
    password = "super-secret-password"
    client.post("/auth/register", json={"email": email, "password": password})
    login_response = client.post("/auth/login", json={"email": email, "password": password})
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def pattern_payload(name: str | None = None) -> dict:
    return {
        "name": name or f"Custom Pattern {uuid.uuid4()}",
        "intent": "Solve a specific agent coordination problem.",
        "structure": "Planner creates steps and executor runs them.",
        "when_to_use": "Use for multi-step implementation tasks.",
        "when_not_to_use": "Avoid for simple one-shot answers.",
        "prerequisites": "Structured plan schema and task executor.",
        "references": ["https://example.com/pattern"],
        "tags": ["planning", "execution"],
        "source": "test",
    }


def test_pattern_endpoints_require_authentication(client):
    response = client.get("/patterns")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "missing_token"


def test_create_get_list_update_delete_pattern(client):
    headers = auth_headers(client)

    create_response = client.post("/patterns", json=pattern_payload(), headers=headers)
    assert create_response.status_code == 201
    created = create_response.json()
    assert created["id"]
    assert created["tags"] == ["planning", "execution"]

    get_response = client.get(f"/patterns/{created['id']}", headers=headers)
    assert get_response.status_code == 200
    assert get_response.json()["id"] == created["id"]

    list_response = client.get("/patterns", headers=headers)
    assert list_response.status_code == 200
    assert any(item["id"] == created["id"] for item in list_response.json()["items"])

    update_response = client.patch(
        f"/patterns/{created['id']}",
        json={"intent": "Updated intent", "tags": ["updated"]},
        headers=headers,
    )
    assert update_response.status_code == 200
    assert update_response.json()["intent"] == "Updated intent"
    assert update_response.json()["version"] == created["version"] + 1

    delete_response = client.delete(f"/patterns/{created['id']}", headers=headers)
    assert delete_response.status_code == 204

    missing_response = client.get(f"/patterns/{created['id']}", headers=headers)
    assert missing_response.status_code == 404


def test_pattern_duplicate_name_is_rejected(client):
    headers = auth_headers(client)
    payload = pattern_payload()

    first_response = client.post("/patterns", json=payload, headers=headers)
    second_response = client.post("/patterns", json=payload, headers=headers)

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json()["error"]["code"] == "pattern_already_exists"


def test_bulk_patterns_is_idempotent_for_existing_names(client):
    headers = auth_headers(client)
    payload = [pattern_payload("Bulk Pattern A"), pattern_payload("Bulk Pattern B")]

    first_response = client.post("/patterns/bulk", json=payload, headers=headers)
    second_response = client.post("/patterns/bulk", json=payload, headers=headers)

    assert first_response.status_code == 201
    assert second_response.status_code == 201
    assert first_response.json()["total"] == 2
    assert second_response.json()["total"] == 2
    assert first_response.json()["items"][0]["id"] == second_response.json()["items"][0]["id"]


def test_pattern_search_returns_ranked_results(client):
    headers = auth_headers(client)
    payload = pattern_payload(f"Search Pattern {uuid.uuid4()}")
    payload["intent"] = "Retrieve documents and ground answers with citations."
    payload["when_to_use"] = "Use when requirements must cite source documents."
    payload["tags"] = ["retrieval", "citations"]
    created = client.post("/patterns", json=payload, headers=headers).json()

    response = client.post(
        "/patterns/search",
        json={"query": "source citations retrieval", "tags": ["retrieval"], "top_k": 5},
        headers=headers,
    )

    assert response.status_code == 200
    results = response.json()["results"]
    assert any(result["id"] == created["id"] for result in results)
    assert all("retrieval" in result["pattern"]["tags"] for result in results)
