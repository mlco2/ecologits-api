from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.catalog.router import api_router_catalog
from app.api.v1.router import api_router_v1
from app.api.v1beta.router import api_router_v1beta
from app.core.config import settings

# OpenAPI tag definitions
tags_metadata = [
    {
        "name": "Estimations",
        "description": "Estimate the environmental impacts of an LLM inference request.",
    },
    {
        "name": "Catalog",
        "description": "Browse the AI providers and models supported by EcoLogits. "
        "Use these endpoints to discover valid values for the estimation request.",
    },
    {
        "name": "Electricity mix",
        "description": "Retrieve the electricity mix composition for a given geographic zone. "
        "This data is used to calculate carbon impacts.",
    },
]

# Create FastAPI instance with metadata
app = FastAPI(
    title=settings.app_name,
    description=settings.description,
    version=settings.app_version,
    docs_url=settings.docs_url,
    redoc_url=settings.redoc_url,
    openapi_tags=tags_metadata,
    contact={
        "name": "EcoLogits",
        "url": "https://ecologits.ai",
    },
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=settings.allowed_methods,
    allow_headers=settings.allowed_headers,
)


@app.get("/health", tags=["Health"], summary="Check API health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


# Include API router with version prefix
# The catalog router is version-independent: it is mounted under every API version.
app.include_router(api_router_v1)
app.include_router(api_router_catalog, prefix="/v1")
app.include_router(api_router_v1beta)
app.include_router(api_router_catalog, prefix="/v1beta")
