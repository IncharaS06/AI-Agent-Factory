def test_healthz_returns_ok(client):
    response = client.get("/healthz")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app_name"] == "AI Agent Factory"
    assert body["app_version"] == "0.1.0"
    assert body["environment"] == "dev"
    assert body["checks"]["sqlite"] == "ok"
    assert body["checks"]["filesystem"] == "ok"
    assert body["checks"]["chroma"] == "ok"
    assert "x-request-id" in response.headers
