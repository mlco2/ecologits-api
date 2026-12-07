from ecologits.electricity_mix_repository import electricity_mixes
from ecologits.estimations.text import text_impacts
from ecologits.model_repository import Providers, models
from ecologits.tracers.utils import ImpactsOutput, llm_impacts
from fastapi import APIRouter, Body, HTTPException

from app.api.v1beta.responses import (
    ELECTRICITY_MIX_RESPONSES,
    ESTIMATIONS_RESPONSES,
    MODELS_RESPONSES,
    PROVIDERS_RESPONSES,
)

api_router_v1beta = APIRouter(prefix="/v1beta")

# Providers accepted by ecologits.estimations.text_impacts.
_TEXT_PROVIDERS = {"openai", "anthropic", "cohere", "google", "mistralai"}
_TEXT_PROVIDER_ALIASES = {"google_genai": "google"}


def compute_text_impacts(
    provider: str,
    model_name: str,
    output_token_count: int,
    datacenter_location: str | None = None,
    request_latency: float | None = None,
) -> ImpactsOutput:
    """Estimate the impacts of a text generation request.

    Args:
        provider: EcoLogits provider ID (e.g. "google_genai", "openai").
        model_name: Provider-specific model name (e.g. "gpt-4o-mini").
        output_token_count: Number of generated tokens.
        datacenter_location: ISO 3166-1 alpha-3 zone; provider default when None.
        request_latency: Measured request latency in seconds; estimated from
            registered TPS/TTFT when None.

    Returns:
        Impacts with model and electricity mix warnings.
    """
    text_provider = _TEXT_PROVIDER_ALIASES.get(provider, provider)
    if text_provider in _TEXT_PROVIDERS:
        return text_impacts(
            model_name=f"{text_provider}/{model_name}",
            input_tokens=0,
            output_tokens=output_token_count,
            provider=text_provider,
            datacenter_location=datacenter_location,
            request_latency=request_latency,
        )

    # shortcut: text_impacts has no Hugging Face support yet and llm_impacts is deprecated
    # as of ecologits 0.12.0; drop this fallback once text_impacts covers Hugging Face.
    return llm_impacts(
        provider=provider,
        model_name=model_name,
        output_token_count=output_token_count,
        request_latency=float("inf") if request_latency is None else request_latency,
        electricity_mix_zone=datacenter_location,
    )


@api_router_v1beta.get(
    "/providers",
    response_model=dict,
    tags=["Catalog"],
    summary="List all supported providers",
    responses=PROVIDERS_RESPONSES,
)
def get_providers():
    try:
        providers_list = [provider.value for provider in Providers]
        return {
            "providers": providers_list,
        }
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to retrieve providers")


@api_router_v1beta.get(
    "/models/{provider_name}",
    response_model=dict,
    tags=["Catalog"],
    summary="List models for a provider",
    description=(
        "Models may include **warning** and **error** indicators "
        "([details](https://ecologits.ai/latest/tutorial/warnings_and_errors/))."
    ),
    responses=MODELS_RESPONSES,
)
def get_models(provider_name: str):
    try:
        provider = Providers[provider_name]
    except KeyError:
        raise HTTPException(status_code=404, detail="Provider not found")

    try:
        filter_model = []
        for model in models.list_models():
            if model.provider == provider:
                filter_model.append(model)
        return {
            "models": filter_model,
        }
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to retrieve models")


@api_router_v1beta.get(
    "/electricity-mix-zones/{zone}",
    response_model=dict,
    tags=["Electricity mix"],
    summary="Get electricity mix for a zone",
    description=(
        "Use ISO 3166-1 alpha-3 codes (`USA`, `FRA`, `DEU`) "
        "(or `WOR` for World average)."
    ),
    responses=ELECTRICITY_MIX_RESPONSES,
)
def get_electricity_mix_zones(zone: str):
    try:
        electricity_mix = electricity_mixes.find_electricity_mix(zone)
    except Exception:
        raise HTTPException(
            status_code=500, detail="Failed to retrieve electricity mix zone"
        )

    if electricity_mix is None:
        raise HTTPException(
            status_code=404,
            detail=f"Electricity mix zone '{zone}' is not supported by EcoLogits",
        )

    return {"electricity_mix": electricity_mix}


@api_router_v1beta.post(
    "/estimations",
    response_model=dict,
    tags=["Estimations"],
    summary="Estimate environmental impacts of an LLM request",
    responses=ESTIMATIONS_RESPONSES,
)
def post_estimations(
    provider: str = Body(
        ...,
        embed=True,
        examples=["openai"],
        description="Provider identifier (use `GET /v1beta/providers` to list valid values).",
    ),
    model_name: str = Body(
        ...,
        embed=True,
        examples=["gpt-4o-mini"],
        description="Model identifier as registered in EcoLogits (use `GET /v1beta/models/{provider}` to list valid values).",
    ),
    output_token_count: int = Body(
        ...,
        embed=True,
        examples=[300],
        description="Number of tokens generated by the model.",
    ),
    request_latency: float | None = Body(
        default=None,
        embed=True,
        examples=[1.5],
        description=(
            "Measured request latency in seconds. When omitted, latency is estimated "
            "from the model's registered throughput (TPS/TTFT) data."
        ),
    ),
    electricity_mix_zone: str | None = Body(
        default=None,
        embed=True,
        examples=["WOR"],
        description=(
            "ISO 3166-1 alpha-3 zone code for the electricity mix. "
            "Defaults to the provider's registered datacenter location. "
            "(use `GET /v1beta/electricity-mix-zones/{zone}` to check zone availability)"
        ),
    ),
):
    try:
        impacts = compute_text_impacts(
            provider=provider,
            model_name=model_name,
            output_token_count=output_token_count,
            datacenter_location=electricity_mix_zone,
            request_latency=request_latency,
        )

    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to Estimate impacts")

    if impacts.errors:
        # Hard failures (unknown model/zone) are client errors: no estimate is computed.
        raise HTTPException(
            status_code=404, detail=[e.model_dump() for e in impacts.errors]
        )
    return {"impacts": impacts}
