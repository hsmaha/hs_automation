"""HTTP API for triggering ApplyBoard, Crizac, and BPP automation."""

from __future__ import annotations

import os
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.service import (
    run_applyboard,
    run_bpp,
    run_crizac,
    validate_app_id,
    validate_bpp_record_id,
)

app = FastAPI(
    title="HS Automation API",
    description="Login to ApplyBoard, Crizac, and BPP agent portals.",
    version="1.0.0",
)

_cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://127.0.0.1:8001,http://localhost:8001,"
        "http://127.0.0.1:8000,http://localhost:8000",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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


class CrizacLoginResponse(BaseModel):
    success: bool
    message: str
    final_url: Optional[str] = None


class BppLoginResponse(BaseModel):
    success: bool
    message: str
    final_url: Optional[str] = None


class BppStudentDetails(BaseModel):
    bpp_record_id: Optional[str] = None
    application_id: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None
    birthdate: Optional[str] = None
    app_portal_username: Optional[str] = None
    app_portal_password: Optional[str] = None
    institution: Optional[str] = None
    program: Optional[str] = None
    intake: Optional[str] = None
    status: Optional[str] = None
    status_remark: Optional[str] = None
    conversion_probability: Optional[str] = None
    stage_duration: Optional[str] = None
    offer_issued_date: Optional[str] = None
    scholarship_amount: Optional[str] = None
    acceptance_deadline: Optional[str] = None
    scholarship_feedback: Optional[str] = None
    intent_to_enroll: Optional[str] = None
    committed: Optional[str] = None
    bank_documents: Optional[str] = None
    affidavit_of_support: Optional[str] = None
    i20_issued_date: Optional[str] = None
    visa_booking_date: Optional[str] = None
    visa_granted: Optional[str] = None
    visa_interview_date: Optional[str] = None
    visa_rejected: Optional[str] = None
    enrolled_in_classes: Optional[str] = None


class BppRecordRequest(BaseModel):
    record_id: str = Field(
        ...,
        description="BPP Record ID",
        examples=["P-0750935"],
    )


class BppRecordResponse(BaseModel):
    success: bool
    record_id: str
    message: str
    pipeline_url: Optional[str] = None
    student: Optional[BppStudentDetails] = None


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


@app.post("/crizac/login", response_model=CrizacLoginResponse)
def crizac_login_post() -> CrizacLoginResponse:
    return _crizac_login()


@app.get("/crizac/login", response_model=CrizacLoginResponse)
def crizac_login_get() -> CrizacLoginResponse:
    return _crizac_login()


def _crizac_login() -> CrizacLoginResponse:
    try:
        result = run_crizac(keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    return CrizacLoginResponse(
        success=True,
        message=result.message,
        final_url=result.final_url,
    )


@app.post("/bpp/login", response_model=BppLoginResponse)
def bpp_login_post() -> BppLoginResponse:
    return _bpp_login()


@app.get("/bpp/login", response_model=BppLoginResponse)
def bpp_login_get() -> BppLoginResponse:
    return _bpp_login()


def _bpp_login() -> BppLoginResponse:
    try:
        result = run_bpp(keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    return BppLoginResponse(
        success=True,
        message=result.message,
        final_url=result.final_url,
    )


@app.post("/bpp/record", response_model=BppRecordResponse)
def bpp_record_post(body: BppRecordRequest) -> BppRecordResponse:
    return _bpp_record(body.record_id)


@app.get("/bpp/record/{record_id}", response_model=BppRecordResponse)
def bpp_record_get(record_id: str) -> BppRecordResponse:
    return _bpp_record(record_id)


def _bpp_record(record_id: str) -> BppRecordResponse:
    try:
        record_id = validate_bpp_record_id(record_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        result = run_bpp(record_id=record_id, keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    student = None
    if result.student_details:
        student = BppStudentDetails(**result.student_details)

    return BppRecordResponse(
        success=True,
        record_id=record_id,
        message=result.message,
        pipeline_url=result.final_url,
        student=student,
    )


def main() -> None:
    import uvicorn

    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    uvicorn.run("src.api:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
