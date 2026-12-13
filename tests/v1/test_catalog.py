from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_catalog_routes_are_shared_with_v1beta():
    """The catalog routes are mounted under /v1 with the same behavior as /v1beta."""
    for path in ("/providers", "/models/openai", "/electricity-mix-zones/WOR"):
        v1_response = client.get(f"/v1{path}")
        v1beta_response = client.get(f"/v1beta{path}")

        assert v1_response.status_code == 200
        assert v1_response.json() == v1beta_response.json()


def test_catalog_routes_errors():
    assert client.get("/v1/models/nope").status_code == 404
    assert client.get("/v1/electricity-mix-zones/XYZ").status_code == 404


def test_v1_does_not_expose_legacy_estimations():
    """The legacy estimation route stays on /v1beta only."""
    payload = {
        "provider": "openai",
        "model_name": "gpt-6-luna",
        "output_token_count": 10,
    }

    assert client.post("/v1/estimations", json=payload).status_code == 404
    assert client.post("/v1beta/estimations/text", json={}).status_code == 404
