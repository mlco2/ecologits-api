from ecologits.estimations.text import text_impacts
from fastapi import APIRouter, Body, HTTPException

from app.api.v1.responses.estimations import ESTIMATIONS_RESPONSES

api_router_v1 = APIRouter(prefix="/v1")


@api_router_v1.post(
    "/estimations/text",
    response_model=dict,
    tags=["Estimations"],
    summary="Estimate environmental impacts of a text generation request",
    description=(
        "Thin wrapper over `ecologits.estimations.text_impacts` (EcoLogits 0.12.0): "
        "the body fields match the function's arguments. "
        "Input tokens and prompt caching are validated but do not affect estimates yet."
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
):
    try:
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
    return {"impacts": impacts}
