import pytest
from ecologits.estimations.text import text_impacts
from ecologits.model_repository import Providers
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_get_providers():
    response = client.get("/v1beta/providers")
    assert response.status_code == 200
    assert "providers" in response.json()
    assert response.json() == {"providers": [provider.value for provider in Providers]}


def test_get_models_valid_provider():
    response = client.get("/v1beta/models/openai")
    assert response.status_code == 200
    assert "models" in response.json()
    assert isinstance(response.json()["models"], list)


def test_get_models_invalid_provider():
    response = client.get("/v1beta/models/invalid_provider")
    assert response.status_code == 404
    assert response.json() == {"detail": "Provider not found"}


def test_find_electricity_mix_zones_valid():
    """Test the GET /electricity-mix-zones/{zone} endpoint with a valid zone"""
    response = client.get("/v1beta/electricity-mix-zones/WOR")
    assert response.status_code == 200

    response_data = response.json()
    assert "electricity_mix" in response_data
    assert response_data["electricity_mix"] is not None
    assert "zone" in response_data["electricity_mix"]
    assert response_data["electricity_mix"]["zone"] == "WOR"


def test_find_electricity_mix_zones_invalid():
    """Test the GET /electricity-mix-zones/{zone} endpoint with an invalid zone"""
    response = client.get("/v1beta/electricity-mix-zones/INVALID")
    assert response.status_code == 404
    assert response.json() == {
        "detail": "Electricity mix zone 'INVALID' is not supported by EcoLogits"
    }


def test_find_electricity_mix_zones_other_valid_zones():
    """Test the GET /electricity-mix-zones/{zone} endpoint with other valid zones"""
    valid_zones = ["WOR", "USA", "FRA"]

    for zone in valid_zones:
        response = client.get(f"/v1beta/electricity-mix-zones/{zone}")
        assert response.status_code == 200

        response_data = response.json()
        assert "electricity_mix" in response_data
        assert response_data["electricity_mix"]["zone"] == zone


def test_post_estimations():
    """Test the POST /estimations endpoint"""
    payload = {
        "provider": "openai",
        "model_name": "gpt-4o-mini",
        "output_token_count": 300,
        "request_latency": 1.5,
        "electricity_mix_zone": "WOR",
    }

    # Get the expected impacts directly from text_impacts
    expected_impacts = text_impacts(
        model_name=f"{payload['provider']}/{payload['model_name']}",
        input_tokens=0,
        output_tokens=payload["output_token_count"],
        provider=payload["provider"],
        datacenter_location=payload["electricity_mix_zone"],
        request_latency=payload["request_latency"],
    )

    # Call the API endpoint
    response = client.post("/v1beta/estimations", json=payload)
    assert response.status_code == 200

    response_data = response.json()
    assert "impacts" in response_data
    assert response_data["impacts"] is not None

    # Compare the impacts data - convert expected_impacts to dict for comparison
    expected_impacts_dict = expected_impacts.model_dump()
    assert response_data["impacts"] == expected_impacts_dict


def test_post_estimations_default_electricity_mix():
    """Test the POST /estimations endpoint without electricity_mix_zone (should use provider default)"""
    payload = {
        "provider": "openai",
        "model_name": "gpt-4o-mini",
        "output_token_count": 150,
        "request_latency": 0.8,
        # electricity_mix_zone not provided, should default to the provider's
        # registered datacenter location
    }

    # Get the expected impacts directly from text_impacts
    expected_impacts = text_impacts(
        model_name=f"{payload['provider']}/{payload['model_name']}",
        input_tokens=0,
        output_tokens=payload["output_token_count"],
        provider=payload["provider"],
        datacenter_location=None,
        request_latency=payload["request_latency"],
    )

    response = client.post("/v1beta/estimations", json=payload)
    assert response.status_code == 200

    response_data = response.json()
    assert "impacts" in response_data
    assert response_data["impacts"] is not None

    # Compare the impacts data - convert expected_impacts to dict for comparison
    expected_impacts_dict = expected_impacts.model_dump()
    assert response_data["impacts"] == expected_impacts_dict


def test_post_estimations_missing_required_fields():
    """Test the POST /estimations endpoint with missing required fields"""
    payload = {
        "provider": "openai",
        "model_name": "gpt-4o-mini",
        # Missing output_token_count and request_latency
    }

    response = client.post("/v1beta/estimations", json=payload)
    assert response.status_code == 422  # Unprocessable Entity for validation errors


def test_post_estimations_provider_alias():
    """Test the POST /estimations endpoint with a provider alias (google_genai -> google)"""
    payload = {
        "provider": "google_genai",
        "model_name": "gemini-2.5-flash",
        "output_token_count": 300,
        "request_latency": 1.5,
    }

    response = client.post("/v1beta/estimations", json=payload)
    assert response.status_code == 200
    assert response.json()["impacts"]["errors"] is None


def test_post_estimations_unknown_model():
    """Unknown model returns 404 with the error details"""
    payload = {
        "provider": "openai",
        "model_name": "not-a-real-model",
        "output_token_count": 300,
    }

    response = client.post("/v1beta/estimations", json=payload)
    assert response.status_code == 404
    detail = response.json()["detail"]
    assert detail[0]["code"] == "model-not-registered"
    assert "not-a-real-model" in detail[0]["message"]


def test_post_estimations_unknown_zone():
    """Unknown electricity mix zone returns 404 with the error details"""
    payload = {
        "provider": "openai",
        "model_name": "gpt-4o-mini",
        "output_token_count": 300,
        "electricity_mix_zone": "INVALID",
    }

    response = client.post("/v1beta/estimations", json=payload)
    assert response.status_code == 404
    assert response.json()["detail"][0]["code"] == "zone-not-registered"


@pytest.mark.parametrize(
    "payload",
    [
        # Negative token count
        {"provider": "openai", "model_name": "gpt-4o-mini", "output_token_count": -1},
        # Non-positive latency
        {
            "provider": "openai",
            "model_name": "gpt-4o-mini",
            "output_token_count": 300,
            "request_latency": 0,
        },
    ],
)
def test_post_estimations_invalid_input(payload):
    """Invalid token count or latency is rejected with 422, not 500"""
    response = client.post("/v1beta/estimations", json=payload)
    assert response.status_code == 422


def test_post_estimations_without_latency():
    """Omitted latency is estimated from registered TPS/TTFT data"""
    payload = {
        "provider": "openai",
        "model_name": "gpt-4o-mini",
        "output_token_count": 300,
    }

    response = client.post("/v1beta/estimations", json=payload)
    assert response.status_code == 200
    assert response.json()["impacts"]["errors"] is None
    assert response.json()["impacts"]["energy"]["value"] is not None


def test_post_estimations_huggingface_fallback():
    """huggingface_hub is not supported by text_impacts and falls back to llm_impacts"""
    payload = {
        "provider": "huggingface_hub",
        "model_name": "databricks/dolly-v2-12b",
        "output_token_count": 100,
        "request_latency": 1.5,
    }

    response = client.post("/v1beta/estimations", json=payload)
    assert response.status_code == 200
    assert response.json()["impacts"]["errors"] is None
    assert response.json()["impacts"]["energy"]["value"] is not None
