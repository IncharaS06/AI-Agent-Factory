import uuid


def unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4()}@example.com"


def auth_headers(client, prefix: str = "project-user") -> dict[str, str]:
    email = unique_email(prefix)
    password = "super-secret-password"
    client.post("/auth/register", json={"email": email, "password": password})
    login_response = client.post("/auth/login", json={"email": email, "password": password})
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_create_project_requires_authentication(client):
    response = client.post("/projects", json={"name": "Unauthenticated"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "missing_token"


def test_create_project(client):
    headers = auth_headers(client)

    response = client.post(
        "/projects",
        json={"name": "Agent Factory", "description": "Demo project"},
        headers=headers,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Agent Factory"
    assert body["description"] == "Demo project"
    assert body["status"] == "draft"
    assert body["id"]
    assert body["owner_user_id"]


def test_list_projects_only_returns_current_users_projects(client):
    first_headers = auth_headers(client, "project-owner-a")
    second_headers = auth_headers(client, "project-owner-b")

    first_project = client.post(
        "/projects",
        json={"name": "Owner A Project"},
        headers=first_headers,
    ).json()
    client.post(
        "/projects",
        json={"name": "Owner B Project"},
        headers=second_headers,
    )

    response = client.get("/projects", headers=first_headers)

    assert response.status_code == 200
    body = response.json()
    ids = {project["id"] for project in body["items"]}
    assert first_project["id"] in ids
    assert all(
        project["owner_user_id"] == first_project["owner_user_id"]
        for project in body["items"]
    )


def test_get_project_returns_404_for_other_owner(client):
    owner_headers = auth_headers(client, "project-owner")
    other_headers = auth_headers(client, "other-owner")

    project = client.post(
        "/projects",
        json={"name": "Private Project"},
        headers=owner_headers,
    ).json()

    response = client.get(f"/projects/{project['id']}", headers=other_headers)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "project_not_found"


def test_patch_project(client):
    headers = auth_headers(client)
    project = client.post(
        "/projects",
        json={"name": "Before", "description": "Before description"},
        headers=headers,
    ).json()

    response = client.patch(
        f"/projects/{project['id']}",
        json={"name": "After", "description": "After description", "status": "ready"},
        headers=headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "After"
    assert body["description"] == "After description"
    assert body["status"] == "ready"
