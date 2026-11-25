"""OnboardIQ — AI-powered customer data onboarding pipeline."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from onboardiq.api.routes import router

app = FastAPI(
    title="OnboardIQ API",
    version="0.1.0",
    description="AI-powered customer data onboarding: ingest, map, normalize, validate, dedupe, load.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/healthz", tags=["health"])
async def healthz():
    return {"status": "ok", "service": "onboardiq"}
