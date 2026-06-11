"""HTTP API for triggering ApplyBoard automation."""

from __future__ import annotations

import os
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.service import run_applyboard, validate_app_id

app = FastAPI(
    title="HS Automation API",
    description="Login to ApplyBoard and open applications by ID.",
    version="1.0.0",
)


class OpenApplicationRequest(BaseModel):
    app_id: str = Field(
        ...,
        description="7-digit ApplyBoard application ID",
        examples=["5603417"],
    )


class RequirementItem(BaseModel):
    name: str
    detail_url: Optional[str] = None


class RequirementsData(BaseModel):
    pending: List[RequirementItem]
    in_review: List[RequirementItem]


class OpenApplicationResponse(BaseModel):
    success: bool
    app_id: str
    message: str
    application_url: Optional[str] = None
    applications_list_url: Optional[str] = None
    requirements: Optional[RequirementsData] = None


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/applyboard/open-application", response_model=OpenApplicationResponse)
def open_application_post(body: OpenApplicationRequest) -> OpenApplicationResponse:
    return _open_application(body.app_id)


@app.get("/applyboard/open-application/{app_id}", response_model=OpenApplicationResponse)
def open_application_get(app_id: str) -> OpenApplicationResponse:
    return _open_application(app_id)


def _open_application(app_id: str) -> OpenApplicationResponse:
    try:
        app_id = validate_app_id(app_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    result = run_applyboard(app_id=app_id, keep_open=False)

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    application_url = result.opened_urls[0] if result.opened_urls else None
    requirements = None

    if result.requirements:
        requirements = RequirementsData(
            pending=[
                RequirementItem(**item) for item in result.requirements.get("pending", [])
            ],
            in_review=[
                RequirementItem(**item) for item in result.requirements.get("in_review", [])
            ],
        )

    return OpenApplicationResponse(
        success=True,
        app_id=app_id,
        message=result.message,
        application_url=application_url,
        applications_list_url=result.final_url,
        requirements=requirements,
    )


def main() -> None:
    import uvicorn

    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    uvicorn.run("src.api:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
