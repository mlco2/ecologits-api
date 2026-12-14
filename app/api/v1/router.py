from ecologits.electricity_mix_repository import electricity_mixes
from ecologits.estimations.text import _resolve_deployment, text_impacts
from ecologits.estimations.video import video_impacts
from ecologits.impacts.llm import compute_llm_impacts
from ecologits.model_repository import ParametersMoE, models
from ecologits.tracers.utils import (
    PROVIDER_CONFIG_MAP,
    ImpactsOutput,
    _validate_datacenter_override,
)
from fastapi import APIRouter, Body, HTTPException

from app.api.v1.responses.estimations import ESTIMATIONS_RESPONSES

api_router_v1 = APIRouter(prefix="/v1")


def _expert_text_impacts(
    model_name: str,
    provider: str | None,
    output_tokens: int,
    request_latency: float | None,
    datacenter_location: str | None,
    datacenter_pue: float | None,
    datacenter_wue: float | None,
    model_active_parameter_count: float | None,
    model_total_parameter_count: float | None,
    tps: float | None,
    ttft: float | None,
) -> ImpactsOutput:
    """Compute impacts with the expert overrides, resolving the other inputs like `text_impacts` does.

    `text_impacts` must have been called first with the same model and provider: it validates
    the inputs and guarantees the deployment resolves.
    """
    # shortcut: `_resolve_deployment` is private to ecologits, replace it if the library exposes it.
    internal_provider, registered_name = _resolve_deployment(model_name, provider)
    model = models.find_model(provider=internal_provider, model_name=registered_name)
    provider_config = PROVIDER_CONFIG_MAP[internal_provider]

    if isinstance(model.architecture.parameters, ParametersMoE):
        active_params = model.architecture.parameters.active
        total_params = model.architecture.parameters.total
    else:
        active_params = total_params = model.architecture.parameters

    electricity_mix = electricity_mixes.find_electricity_mix(
        zone=datacenter_location or provider_config.datacenter_location or "WOR"
    )
    impacts = compute_llm_impacts(
        model_active_parameter_count=(
            active_params
            if model_active_parameter_count is None
            else model_active_parameter_count
        ),
        model_total_parameter_count=total_params
        if model_total_parameter_count is None
        else model_total_parameter_count,
        output_token_count=output_tokens,
        request_latency=request_latency,
        if_electricity_mix_adpe=electricity_mix.adpe,
        if_electricity_mix_pe=electricity_mix.pe,
        if_electricity_mix_gwp=electricity_mix.gwp,
        if_electricity_mix_wue=electricity_mix.wue,
        datacenter_pue=datacenter_pue
        if datacenter_pue is not None
        else provider_config.datacenter_pue,
        datacenter_wue=datacenter_wue
        if datacenter_wue is not None
        else provider_config.datacenter_wue,
        tps=model.deployment.tps if tps is None else tps,
        ttft=model.deployment.ttft if ttft is None else ttft,
    )
    impacts = ImpactsOutput.model_validate(impacts.model_dump())
    for warning in model.warnings + electricity_mix.warnings:
        impacts.add_warning(warning)
    return impacts


@api_router_v1.post(
    "/estimations/text",
    response_model=dict,
    tags=["Estimations"],
    summary="Estimate environmental impacts of a text generation request",
    description=(
        "Thin wrapper over `ecologits.estimations.text_impacts` (EcoLogits 0.12.0): "
        "the body fields match the function's arguments. "
        "Input tokens and prompt caching are validated but do not affect estimates yet. "
        "The expert overrides replace the model's registered values; omit them to keep the defaults."
    ),
    responses=ESTIMATIONS_RESPONSES,
)
def post_estimations_text(
    model_name: str = Body(
        ...,
        embed=True,
        examples=["openai/gpt-6-luna"],
        description="EcoLogits model ID: the developer's namespace and the model name (e.g. `openai/gpt-6-luna`).",
    ),
    input_tokens: int = Body(
        ...,
        embed=True,
        examples=[100],
        description=(
            "Total input tokens, including prompt cache tokens. Must be non-negative. "
            "Currently does not affect estimates."
        ),
    ),
    output_tokens: int = Body(
        ...,
        embed=True,
        examples=[300],
        description=(
            "Number of generated tokens, including reasoning tokens when applicable. Must be non-negative."
        ),
    ),
    provider: str | None = Body(
        default=None,
        embed=True,
        examples=["openai"],
        description=(
            "Hosting service: `openai`, `anthropic`, `cohere`, `google` or `mistralai`. "
            "When omitted, the model developer's own API is used if registered. "
            "Hugging Face is not supported yet."
        ),
    ),
    request_latency: float | None = Body(
        default=None,
        embed=True,
        examples=[1.5],
        description=(
            "Measured request latency in seconds; must be finite and positive. "
            "The estimated generation latency is capped by this value. "
            "Latency is estimated when omitted."
        ),
    ),
    datacenter_location: str | None = Body(
        default=None,
        embed=True,
        examples=["WOR"],
        description=(
            "Electricity mix zone, using ISO 3166-1 alpha-3 codes or an aggregate zone such as `WOR`. "
            "Uses the provider's default location when omitted."
        ),
    ),
    datacenter_pue: float | None = Body(
        default=None,
        embed=True,
        examples=[1.2],
        description="Datacenter Power Usage Effectiveness (>= 1). Uses the provider default when omitted.",
    ),
    datacenter_wue: float | None = Body(
        default=None,
        embed=True,
        examples=[0.6],
        description="Datacenter Water Usage Effectiveness in L/kWh (>= 0). Uses the provider default when omitted.",
    ),
    cache_read_tokens: int | None = Body(
        default=None,
        embed=True,
        description=(
            "Input tokens reused from the prompt cache; a subset of `input_tokens`. "
            "`0` means no cache reads, omitted means unknown. Currently does not affect estimates."
        ),
    ),
    cache_write_tokens: int | None = Body(
        default=None,
        embed=True,
        description=(
            "Input tokens written to the prompt cache; a subset of `input_tokens`. "
            "`0` means no cache writes, omitted means unknown. Currently does not affect estimates."
        ),
    ),
    model_active_parameter_count: float | None = Body(
        default=None,
        embed=True,
        gt=0,
        examples=[3.8],
        description=(
            "Expert override: active parameter count in billions (> 0). "
            "Omit to use the model's registered value, keeping its min/max range. "
            "When every model input is a plain number, impact values are plain numbers "
            "instead of min/max intervals."
        ),
    ),
    model_total_parameter_count: float | None = Body(
        default=None,
        embed=True,
        gt=0,
        examples=[38],
        description=(
            "Expert override: total parameter count in billions (> 0). "
            "Omit to use the model's registered value, keeping its min/max range. "
            "When every model input is a plain number, impact values are plain numbers "
            "instead of min/max intervals."
        ),
    ),
    tps: float | None = Body(
        default=None,
        embed=True,
        gt=0,
        examples=[65],
        description=(
            "Expert override: generation speed in tokens per second (> 0), used to estimate latency. "
            "Omit to use the model's registered value. Ignored when `request_latency` is lower "
            "than the resulting latency."
        ),
    ),
    ttft: float | None = Body(
        default=None,
        embed=True,
        ge=0,
        examples=[2.17],
        description=(
            "Expert override: time to first token in seconds (>= 0), used to estimate latency. "
            "Omit to use the model's registered value. Ignored when `request_latency` is lower "
            "than the resulting latency."
        ),
    ),
):
    try:
        # Validates the inputs and resolves the deployment, whatever the overrides.
        impacts = text_impacts(
            model_name=model_name,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            provider=provider,
            cache_read_tokens=cache_read_tokens,
            cache_write_tokens=cache_write_tokens,
            datacenter_location=datacenter_location,
            datacenter_pue=datacenter_pue,
            datacenter_wue=datacenter_wue,
            request_latency=request_latency,
        )
    except ValueError as error:
        # Invalid token counts, cache split, PUE/WUE or latency.
        raise HTTPException(status_code=422, detail=str(error))

    if impacts.errors:
        # Unknown model, provider or electricity mix zone: no estimate is computed.
        raise HTTPException(
            status_code=404, detail=[e.model_dump() for e in impacts.errors]
        )
    if any(
        value is not None
        for value in (
            model_active_parameter_count,
            model_total_parameter_count,
            tps,
            ttft,
        )
    ):
        impacts = _expert_text_impacts(
            model_name=model_name,
            provider=provider,
            output_tokens=output_tokens,
            request_latency=request_latency,
            datacenter_location=datacenter_location,
            datacenter_pue=datacenter_pue,
            datacenter_wue=datacenter_wue,
            model_active_parameter_count=model_active_parameter_count,
            model_total_parameter_count=model_total_parameter_count,
            tps=tps,
            ttft=ttft,
        )
    return {"impacts": impacts}


@api_router_v1.post(
    "/estimations/video",
    response_model=dict,
    tags=["Estimations"],
    summary="Estimate environmental impacts of a video generation request",
    description=(
        "Thin wrapper over `ecologits.estimations.video.video_impacts` (EcoLogits 0.12.0): "
        "the body fields match the function's arguments."
    ),
    responses=ESTIMATIONS_RESPONSES,
)
def post_estimations_video(
    model_name: str = Body(
        ...,
        embed=True,
        examples=["google/veo-3.0"],
        description="EcoLogits video model ID: the developer's namespace and the model name (e.g. `google/veo-3.0`).",
    ),
    resolution: str = Body(
        ...,
        embed=True,
        examples=["1080p"],
        description=(
            'Video resolution: a named value (`"720p"`, `"1080p"`, `"4k"`) '
            'or a `"widthxheight"` pair such as `"1920x1080"`. '
            "Other values are rejected."
        ),
    ),
    duration: float = Body(
        ...,
        embed=True,
        gt=0,
        examples=[8],
        description="Length of the video to generate, in seconds (> 0).",
    ),
    with_audio: bool = Body(
        default=True,
        embed=True,
        description="Whether the video generation also includes audio.",
    ),
    datacenter_location: str | None = Body(
        default=None,
        embed=True,
        examples=["WOR"],
        description=(
            "Electricity mix zone, using ISO 3166-1 alpha-3 codes or an aggregate zone such as `WOR`. "
            "Uses the provider's default location when omitted."
        ),
    ),
    datacenter_pue: float | None = Body(
        default=None,
        embed=True,
        examples=[1.2],
        description="Datacenter Power Usage Effectiveness (>= 1). Uses the provider default when omitted.",
    ),
    datacenter_wue: float | None = Body(
        default=None,
        embed=True,
        examples=[0.6],
        description="Datacenter Water Usage Effectiveness in L/kWh (>= 0). Uses the provider default when omitted.",
    ),
):
    try:
        # `video_impacts` validates the resolution but, unlike the text path, not PUE/WUE.
        _validate_datacenter_override("datacenter_pue", datacenter_pue, 1)
        _validate_datacenter_override("datacenter_wue", datacenter_wue, 0)
        impacts = video_impacts(
            model_name=model_name,
            resolution=resolution,
            duration=duration,
            with_audio=with_audio,
            datacenter_location=datacenter_location,
            datacenter_pue=datacenter_pue,
            datacenter_wue=datacenter_wue,
        )
    except ValueError as error:
        # Invalid resolution or datacenter PUE/WUE.
        raise HTTPException(status_code=422, detail=str(error))

    if impacts.errors:
        # Unknown video model or electricity mix zone: no estimate is computed.
        raise HTTPException(
            status_code=404, detail=[e.model_dump() for e in impacts.errors]
        )
    return {"impacts": impacts}
