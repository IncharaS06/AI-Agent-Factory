import uuid


def unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4()}@example.com"


def auth_headers(client, prefix: str = "document-user") -> dict[str, str]:
    email = unique_email(prefix)
    password = "super-secret-password"
    client.post("/auth/register", json={"email": email, "password": password})
    login_response = client.post("/auth/login", json={"email": email, "password": password})
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_project(client, headers: dict[str, str]) -> dict:
    response = client.post(
        "/projects",
        json={"name": f"Document Project {uuid.uuid4()}"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def test_upload_txt_document_and_get_sections(client):
    headers = auth_headers(client)
    project = create_project(client, headers)

    response = client.post(
        f"/projects/{project['id']}/documents",
        data={"kind": "BRD"},
        files={"file": ("sample.txt", b"Goal: Build it\nRequirement: Upload docs", "text/plain")},
        headers=headers,
    )

    assert response.status_code == 202
    uploaded = response.json()
    assert uploaded["filename"] == "sample.txt"
    assert uploaded["kind"] == "BRD"
    assert uploaded["parse_status"] == "pending"

    detail_response = client.get(
        f"/projects/{project['id']}/documents/{uploaded['id']}",
        headers=headers,
    )
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["parse_status"] == "ready"
    assert detail["section_count"] == 1
    assert detail["chunk_count"] == 1

    sections_response = client.get(
        f"/projects/{project['id']}/documents/{uploaded['id']}/sections",
        headers=headers,
    )
    assert sections_response.status_code == 200
    sections = sections_response.json()
    assert sections["total"] == 1
    assert sections["items"][0]["section_id"].endswith("-S0001")
    assert "Goal" in sections["items"][0]["text_preview"]


def test_upload_same_content_is_idempotent(client):
    headers = auth_headers(client)
    project = create_project(client, headers)
    files = {"file": ("sample.txt", b"same content", "text/plain")}

    first_response = client.post(
        f"/projects/{project['id']}/documents",
        data={"kind": "PRD"},
        files=files,
        headers=headers,
    )
    second_response = client.post(
        f"/projects/{project['id']}/documents",
        data={"kind": "PRD"},
        files={"file": ("sample.txt", b"same content", "text/plain")},
        headers=headers,
    )

    assert first_response.status_code == 202
    assert second_response.status_code == 200
    assert first_response.json()["id"] == second_response.json()["id"]


def test_upload_rejects_unsupported_document_type(client):
    headers = auth_headers(client)
    project = create_project(client, headers)

    response = client.post(
        f"/projects/{project['id']}/documents",
        files={"file": ("sample.exe", b"bad", "application/octet-stream")},
        headers=headers,
    )

    assert response.status_code == 415
    assert response.json()["error"]["code"] == "unsupported_document_type"


def test_document_wrong_project_returns_404(client):
    owner_headers = auth_headers(client, "document-owner")
    other_headers = auth_headers(client, "document-other")
    owner_project = create_project(client, owner_headers)
    other_project = create_project(client, other_headers)

    upload_response = client.post(
        f"/projects/{owner_project['id']}/documents",
        files={"file": ("sample.txt", b"private", "text/plain")},
        headers=owner_headers,
    )
    document_id = upload_response.json()["id"]

    response = client.get(
        f"/projects/{other_project['id']}/documents/{document_id}",
        headers=other_headers,
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "document_not_found"
