def test_not_found_uses_error_envelope(client):
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    body = response.json()
    assert body == {
        "error": {
            "code": "not_found",
            "message": "Not Found",
            "details": None,
        }
    }
