import pytest
from ecologits.estimations.text import text_impacts
from ecologits.estimations.video import video_impacts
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


def post_expert(**overrides: float) -> dict:
    """Post an expert request on openai/gpt-6-luna and return the impacts."""
    payload = {
        "model_name": "openai/gpt-6-luna",
        "input_tokens": 0,
        "output_tokens": 300,
    } | overrides
    return client.post("/v1/estimations/text", json=payload).json()


def test_post_estimations_text_expert_overrides_equal_to_registered_values():
    """Overriding with the model's own registered values changes nothing."""
    # Registered for openai/gpt-6-luna: tps 65.0, ttft 2.17.
    overrides = post_expert(tps=65.0, ttft=2.17)

    assert overrides == post_expert()


def test_post_estimations_text_expert_parameter_override():
    """A parameter override replaces the model's min/max range by a plain number."""
    baseline = post_expert()["impacts"]["energy"]["value"]
    # Registered active parameters for openai/gpt-6-luna: 3.8 to 11 billions.
    energy = post_expert(model_active_parameter_count=3.8)["impacts"]["energy"]["value"]

    assert energy == baseline["min"]


def test_post_estimations_text_expert_latency_override():
    """A lower throughput raises the energy, and a measured latency caps it."""
    baseline = post_expert()["impacts"]["energy"]["value"]

    slow = post_expert(tps=10)["impacts"]["energy"]
    capped = post_expert(tps=10, request_latency=1.5)["impacts"]["energy"]
    measured = post_expert(request_latency=1.5)["impacts"]["energy"]

    assert slow["value"]["min"] > baseline["max"]
    assert capped == measured


@pytest.mark.parametrize(
    "override",
    [
        {"model_active_parameter_count": 0},
        {"model_active_parameter_count": -1},
        {"model_total_parameter_count": 0},
        {"tps": 0},
        {"ttft": -1},
        {"tps": "fast"},
    ],
)
def test_post_estimations_text_expert_override_invalid(override: float):
    """Expert overrides must be positive numbers, or non-negative for `ttft`."""
    response = client.post(
        "/v1/estimations/text",
        json={
            "model_name": "openai/gpt-6-luna",
            "input_tokens": 0,
            "output_tokens": 300,
        }
        | override,
    )

    assert response.status_code == 422


def test_post_estimations_text_expert_override_unknown_model():
    """Expert overrides do not bypass the unknown-model check."""
    response = client.post(
        "/v1/estimations/text",
        json={
            "model_name": "openai/does-not-exist",
            "input_tokens": 0,
            "output_tokens": 300,
            "tps": 10,
        },
    )

    assert response.status_code == 404


def test_post_estimations_video():
    """The route is a thin wrapper over ecologits.estimations.video_impacts."""
    payload = {
        "model_name": "google/veo-3.0",
        "resolution": "1080p",
        "duration": 8,
        "with_audio": True,
        "datacenter_location": "WOR",
    }

    response = client.post("/v1/estimations/video", json=payload)

    assert response.status_code == 200
    expected = video_impacts(**payload).model_dump()
    assert response.json() == {"impacts": expected}


@pytest.mark.parametrize(
    "model_name",
    ["does-not-exist/veo-3.0", "google/does-not-exist"],
)
def test_post_estimations_video_not_found(model_name: str):
    """Unknown video model returns 404 with the EcoLogits errors."""
    payload = {"model_name": model_name, "resolution": "1080p", "duration": 8}

    response = client.post("/v1/estimations/video", json=payload)

    assert response.status_code == 404


@pytest.mark.parametrize("resolution", ["999x999x999", "not-a-resolution", "2160x"])
def test_post_estimations_video_invalid_resolution(resolution: str):
    """Unsupported or malformed resolutions return 422."""
    payload = {"model_name": "google/veo-3.0", "resolution": resolution, "duration": 8}

    response = client.post("/v1/estimations/video", json=payload)

    assert response.status_code == 422


@pytest.mark.parametrize(
    "override",
    [
        {"duration": 0},
        {"datacenter_pue": 0.5},
        {"datacenter_wue": -1},
    ],
)
def test_post_estimations_video_invalid(override: dict):
    """Invalid duration and datacenter overrides return 422, as on the text route."""
    payload = {
        "model_name": "google/veo-3.0",
        "resolution": "1080p",
        "duration": 8,
    } | override

    response = client.post("/v1/estimations/video", json=payload)

    assert response.status_code == 422
