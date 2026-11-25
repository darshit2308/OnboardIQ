"""OnboardIQ API routes."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/healthz")
async def healthz():
    return {"status": "ok"}


# Endpoints (stubs — implemented in later steps)
# POST   /onboardings              — upload file, create run
# GET    /onboardings/{id}         — run status + stage breakdown
# GET    /onboardings/{id}/report  — run report (HTML/MD)
# POST   /onboardings/{id}/approve — approve mapping spec
# GET    /customers/{id}/ask       — notes Q&A with citations
# GET    /healthz
