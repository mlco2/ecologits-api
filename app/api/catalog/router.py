from ecologits.electricity_mix_repository import electricity_mixes
from ecologits.model_repository import Providers, models
from fastapi import APIRouter, HTTPException

from app.api.catalog.responses import (
    ELECTRICITY_MIX_RESPONSES,
    MODELS_RESPONSES,
    PROVIDERS_RESPONSES,
)

# Version-independent routes: mounted under each API version prefix in app.main.
api_router_catalog = APIRouter()


@api_router_catalog.get(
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


@api_router_catalog.get(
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


@api_router_catalog.get(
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
