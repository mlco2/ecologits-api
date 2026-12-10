import pytest
from ecologits.estimations.text import text_impacts
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_post_estimations_text():
    """The route is a thin wrapper over ecologits.estimations.text_impacts."""
    payload = {
        "model_name": "openai/gpt-6-luna",
        "input_tokens": 100,
        "output_tokens": 300,
        "request_latency": 1.5,
        "datacenter_location": "WOR",
    }

    response = client.post("/v1/estimations/text", json=payload)

    assert response.status_code == 200
    expected = text_impacts(
        model_name="openai/gpt-6-luna",
        input_tokens=100,
        output_tokens=300,
        request_latency=1.5,
        datacenter_location="WOR",
    ).model_dump()
    assert response.json() == {"impacts": expected}


def test_post_estimations_text_defaults():
    """Optional fields fall back to the EcoLogits provider defaults."""
    payload = {
        "model_name": "openai/gpt-6-luna",
        "input_tokens": 0,
        "output_tokens": 300,
    }

    response = client.post("/v1/estimations/text", json=payload)

    assert response.status_code == 200
    assert response.json()["impacts"]["gwp"]["value"]["min"] > 0


@pytest.mark.parametrize(
    ("payload", "code"),
    [
        (
            {
                "model_name": "openai/does-not-exist",
                "input_tokens": 0,
                "output_tokens": 10,
            },
            "model-not-registered",
        ),
        (
            {
                "model_name": "gpt-6-luna",
                "input_tokens": 0,
                "output_tokens": 10,
                "provider": "openai",
            },
            "model-not-registered",
        ),
        (
            {
                "model_name": "openai/gpt-6-luna",
                "input_tokens": 0,
                "output_tokens": 10,
                "provider": "nope",
            },
            "model-not-registered",
        ),
        (
            {
                "model_name": "openai/gpt-6-luna",
                "input_tokens": 0,
                "output_tokens": 10,
                "datacenter_location": "XYZ",
            },
            "zone-not-registered",
        ),
    ],
)
def test_post_estimations_text_not_found(payload, code):
    """Unknown model, provider or zone returns 404 with the EcoLogits errors."""
    response = client.post("/v1/estimations/text", json=payload)

    assert response.status_code == 404
    assert [error["code"] for error in response.json()["detail"]] == [code]


@pytest.mark.parametrize(
    "payload",
    [
        {"model_name": "openai/gpt-6-luna", "input_tokens": -1, "output_tokens": 10},
        {"model_name": "openai/gpt-6-luna", "input_tokens": 0, "output_tokens": -1},
        {
            "model_name": "openai/gpt-6-luna",
            "input_tokens": 1,
            "output_tokens": 10,
            "cache_read_tokens": 2,
        },
        {
            "model_name": "openai/gpt-6-luna",
            "input_tokens": 0,
            "output_tokens": 10,
            "request_latency": 0,
        },
        {
            "model_name": "openai/gpt-6-luna",
            "input_tokens": 0,
            "output_tokens": 10,
            "datacenter_pue": 0.5,
        },
        {
            "model_name": "openai/gpt-6-luna",
            "input_tokens": 0,
            "output_tokens": 10,
            "datacenter_wue": -1,
        },
        {"model_name": "openai/gpt-6-luna", "input_tokens": 0},
        {"model_name": "openai/gpt-6-luna", "output_tokens": 10},
    ],
)
def test_post_estimations_text_invalid(payload):
    """Invalid token counts, overrides and missing fields return 422."""
    response = client.post("/v1/estimations/text", json=payload)

    assert response.status_code == 422
