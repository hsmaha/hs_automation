"""HTTP API for triggering ApplyBoard, Crizac, BPP, and Adventus automation."""

from __future__ import annotations

import os
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.service import (
    run_adventus,
    run_applyboard,
    run_arden,
    run_bpp,
    run_crizac,
    run_globalacademia,
    run_gus,
    run_into,
    run_msm,
    run_murdoch,
    run_newcastle,
    run_stmary,
    run_studygroup,
    run_univive,
    validate_app_id,
    validate_arden_student_id,
    validate_bpp_record_id,
    validate_globalacademia_app_id,
    validate_studygroup_student_id,
    validate_univive_ref_id,
)

app = FastAPI(
    title="HS Automation API",
    description="Login to ApplyBoard, Crizac, BPP, MSM Unify, Arden, Newcastle University, Murdoch University, INTO Global, Adventus, GUS, St Mary's University, Study Group, and Global Academia portals.",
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


class MsmLoginResponse(BaseModel):
    success: bool
    message: str
    final_url: Optional[str] = None


class ArdenLoginResponse(BaseModel):
    success: bool
    message: str
    final_url: Optional[str] = None


class NewcastleLoginResponse(BaseModel):
    success: bool
    message: str
    final_url: Optional[str] = None


class MurdochLoginResponse(BaseModel):
    success: bool
    message: str
    final_url: Optional[str] = None


class IntoLoginResponse(BaseModel):
    success: bool
    message: str
    final_url: Optional[str] = None


class AdventusLoginResponse(BaseModel):
    success: bool
    message: str
    final_url: Optional[str] = None


class GUSLoginResponse(BaseModel):
    success: bool
    message: str
    final_url: Optional[str] = None


class GlobalAcademiaLoginResponse(BaseModel):
    success: bool
    message: str
    final_url: Optional[str] = None


class GlobalAcademiaApplicationRequest(BaseModel):
    app_id: str = Field(
        ...,
        description="Global Academia application ID",
        examples=["APP-00000786"],
    )


class GlobalAcademiaApplicationDetails(BaseModel):
    app_id: Optional[str] = None
    applicant_name: Optional[str] = None
    university_name: Optional[str] = None
    applied_programs: Optional[str] = None
    stage: Optional[str] = None
    status: Optional[str] = None
    status_reason: Optional[str] = None
    agency_name: Optional[str] = None
    page_url: Optional[str] = None


class GlobalAcademiaApplicationResponse(BaseModel):
    success: bool
    app_id: str
    message: str
    final_url: Optional[str] = None
    application: Optional[GlobalAcademiaApplicationDetails] = None


class StMaryLoginResponse(BaseModel):
    success: bool
    message: str
    final_url: Optional[str] = None


class StudyGroupLoginResponse(BaseModel):
    success: bool
    message: str
    final_url: Optional[str] = None


class StudyGroupApplicantRequest(BaseModel):
    student_id: str = Field(
        ...,
        description="Study Group student ID",
        examples=["2989861"],
    )


class StudyGroupStudentDetails(BaseModel):
    full_name: Optional[str] = None
    student_id: Optional[str] = None
    nationality: Optional[str] = None
    email: Optional[str] = None
    phone_number: Optional[str] = None
    application_id: Optional[str] = None
    application_status: Optional[str] = None
    page_url: Optional[str] = None
    page_text: Optional[str] = None


class StudyGroupApplicantResponse(BaseModel):
    success: bool
    student_id: str
    message: str
    final_url: Optional[str] = None
    student: Optional[StudyGroupStudentDetails] = None


class UniviveLoginResponse(BaseModel):
    success: bool
    message: str
    final_url: Optional[str] = None


class UniviveApplicationRequest(BaseModel):
    ref_id: str = Field(
        ...,
        description="Univive application reference ID",
        examples=["1211861"],
    )


class UniviveDocument(BaseModel):
    name: Optional[str] = None
    url: str
    local_path: Optional[str] = None


class UniviveApplicationDetails(BaseModel):
    ref_id: Optional[str] = None
    page_url: Optional[str] = None
    enrollment_requirements: Optional[str] = None
    enrollment_documents: Optional[str] = None
    documents: List[UniviveDocument] = []


class UniviveApplicationResponse(BaseModel):
    success: bool
    ref_id: str
    message: str
    final_url: Optional[str] = None
    application: Optional[UniviveApplicationDetails] = None


class ArdenApplicantRequest(BaseModel):
    student_id: str = Field(
        ...,
        description="Arden student ID",
        examples=["25209535"],
    )


class ArdenApplicantResponse(BaseModel):
    success: bool
    student_id: str
    message: str
    final_url: Optional[str] = None
    applicant_url: Optional[str] = None
    application_folder: Optional[str] = None
    page_text: Optional[str] = None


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


@app.post("/newcastle/login", response_model=NewcastleLoginResponse)
def newcastle_login_post() -> NewcastleLoginResponse:
    return _newcastle_login()


@app.get("/newcastle/login", response_model=NewcastleLoginResponse)
def newcastle_login_get() -> NewcastleLoginResponse:
    return _newcastle_login()


def _newcastle_login() -> NewcastleLoginResponse:
    try:
        result = run_newcastle(keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    return NewcastleLoginResponse(
        success=True,
        message=result.message,
        final_url=result.final_url,
    )


@app.post("/murdoch/login", response_model=MurdochLoginResponse)
def murdoch_login_post() -> MurdochLoginResponse:
    return _murdoch_login()


@app.get("/murdoch/login", response_model=MurdochLoginResponse)
def murdoch_login_get() -> MurdochLoginResponse:
    return _murdoch_login()


def _murdoch_login() -> MurdochLoginResponse:
    try:
        result = run_murdoch(keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    return MurdochLoginResponse(
        success=True,
        message=result.message,
        final_url=result.final_url,
    )


@app.post("/into/login", response_model=IntoLoginResponse)
def into_login_post() -> IntoLoginResponse:
    return _into_login()


@app.get("/into/login", response_model=IntoLoginResponse)
def into_login_get() -> IntoLoginResponse:
    return _into_login()


def _into_login() -> IntoLoginResponse:
    try:
        result = run_into(keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    return IntoLoginResponse(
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


@app.post("/msm/login", response_model=MsmLoginResponse)
def msm_login_post() -> MsmLoginResponse:
    return _msm_login()


@app.get("/msm/login", response_model=MsmLoginResponse)
def msm_login_get() -> MsmLoginResponse:
    return _msm_login()


def _msm_login() -> MsmLoginResponse:
    try:
        result = run_msm(keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    return MsmLoginResponse(
        success=True,
        message=result.message,
        final_url=result.final_url,
    )


@app.post("/arden/login", response_model=ArdenLoginResponse)
def arden_login_post() -> ArdenLoginResponse:
    return _arden_login()


@app.get("/arden/login", response_model=ArdenLoginResponse)
def arden_login_get() -> ArdenLoginResponse:
    return _arden_login()


def _arden_login() -> ArdenLoginResponse:
    try:
        result = run_arden(keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    return ArdenLoginResponse(
        success=True,
        message=result.message,
        final_url=result.final_url,
    )


@app.post("/arden/open-applicant", response_model=ArdenApplicantResponse)
def arden_open_applicant_post(body: ArdenApplicantRequest) -> ArdenApplicantResponse:
    return _arden_open_applicant(body.student_id)


@app.get("/arden/open-applicant/{student_id}", response_model=ArdenApplicantResponse)
def arden_open_applicant_get(student_id: str) -> ArdenApplicantResponse:
    return _arden_open_applicant(student_id)


def _arden_open_applicant(student_id: str) -> ArdenApplicantResponse:
    try:
        student_id = validate_arden_student_id(student_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        result = run_arden(student_id=student_id, keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    details = result.student_details or {}

    return ArdenApplicantResponse(
        success=True,
        student_id=student_id,
        message=result.message,
        final_url=result.final_url,
        applicant_url=result.opened_urls[0] if result.opened_urls else None,
        application_folder=details.get("application_folder"),
        page_text=details.get("page_text"),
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


@app.post("/adventus/login", response_model=AdventusLoginResponse)
def adventus_login_post() -> AdventusLoginResponse:
    return _adventus_login()


@app.get("/adventus/login", response_model=AdventusLoginResponse)
def adventus_login_get() -> AdventusLoginResponse:
    return _adventus_login()


def _adventus_login() -> AdventusLoginResponse:
    try:
        result = run_adventus(keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    return AdventusLoginResponse(
        success=True,
        message=result.message,
        final_url=result.final_url,
    )


@app.post("/gus/login", response_model=GUSLoginResponse)
def gus_login_post() -> GUSLoginResponse:
    return _gus_login()


@app.get("/gus/login", response_model=GUSLoginResponse)
def gus_login_get() -> GUSLoginResponse:
    return _gus_login()


def _gus_login() -> GUSLoginResponse:
    try:
        result = run_gus(keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    return GUSLoginResponse(
        success=True,
        message=result.message,
        final_url=result.final_url,
    )


@app.post("/globalacademia/login", response_model=GlobalAcademiaLoginResponse)
def globalacademia_login_post() -> GlobalAcademiaLoginResponse:
    return _globalacademia_login()


@app.get("/globalacademia/login", response_model=GlobalAcademiaLoginResponse)
def globalacademia_login_get() -> GlobalAcademiaLoginResponse:
    return _globalacademia_login()


def _globalacademia_login() -> GlobalAcademiaLoginResponse:
    try:
        result = run_globalacademia(keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    return GlobalAcademiaLoginResponse(
        success=True,
        message=result.message,
        final_url=result.final_url,
    )


@app.post("/globalacademia/application", response_model=GlobalAcademiaApplicationResponse)
def globalacademia_application_post(
    body: GlobalAcademiaApplicationRequest,
) -> GlobalAcademiaApplicationResponse:
    return _globalacademia_application(body.app_id)


@app.get(
    "/globalacademia/application/{app_id}",
    response_model=GlobalAcademiaApplicationResponse,
)
def globalacademia_application_get(app_id: str) -> GlobalAcademiaApplicationResponse:
    return _globalacademia_application(app_id)


def _globalacademia_application(app_id: str) -> GlobalAcademiaApplicationResponse:
    try:
        app_id = validate_globalacademia_app_id(app_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        result = run_globalacademia(app_id=app_id, keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    application = None
    if result.student_details:
        application = GlobalAcademiaApplicationDetails(**result.student_details)

    return GlobalAcademiaApplicationResponse(
        success=True,
        app_id=app_id,
        message=result.message,
        final_url=result.final_url,
        application=application,
    )


@app.post("/stmary/login", response_model=StMaryLoginResponse)
def stmary_login_post() -> StMaryLoginResponse:
    return _stmary_login()


@app.get("/stmary/login", response_model=StMaryLoginResponse)
def stmary_login_get() -> StMaryLoginResponse:
    return _stmary_login()


def _stmary_login() -> StMaryLoginResponse:
    try:
        result = run_stmary(keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    return StMaryLoginResponse(
        success=True,
        message=result.message,
        final_url=result.final_url,
    )


@app.post("/studygroup/login", response_model=StudyGroupLoginResponse)
def studygroup_login_post() -> StudyGroupLoginResponse:
    return _studygroup_login()


@app.get("/studygroup/login", response_model=StudyGroupLoginResponse)
def studygroup_login_get() -> StudyGroupLoginResponse:
    return _studygroup_login()


def _studygroup_login() -> StudyGroupLoginResponse:
    try:
        result = run_studygroup(keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    return StudyGroupLoginResponse(
        success=True,
        message=result.message,
        final_url=result.final_url,
    )


@app.post("/studygroup/open-applicant", response_model=StudyGroupApplicantResponse)
def studygroup_open_applicant_post(body: StudyGroupApplicantRequest) -> StudyGroupApplicantResponse:
    return _studygroup_open_applicant(body.student_id)


@app.get("/studygroup/open-applicant/{student_id}", response_model=StudyGroupApplicantResponse)
def studygroup_open_applicant_get(student_id: str) -> StudyGroupApplicantResponse:
    return _studygroup_open_applicant(student_id)


def _studygroup_open_applicant(student_id: str) -> StudyGroupApplicantResponse:
    try:
        student_id = validate_studygroup_student_id(student_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        result = run_studygroup(app_id=student_id, keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    student = None
    if result.student_details:
        student = StudyGroupStudentDetails(**result.student_details)

    return StudyGroupApplicantResponse(
        success=True,
        student_id=student_id,
        message=result.message,
        final_url=result.final_url,
        student=student,
    )


@app.post("/univive/login", response_model=UniviveLoginResponse)
def univive_login_post() -> UniviveLoginResponse:
    return _univive_login()


@app.get("/univive/login", response_model=UniviveLoginResponse)
def univive_login_get() -> UniviveLoginResponse:
    return _univive_login()


def _univive_login() -> UniviveLoginResponse:
    try:
        result = run_univive(keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    return UniviveLoginResponse(
        success=True,
        message=result.message,
        final_url=result.final_url,
    )


@app.post("/univive/application", response_model=UniviveApplicationResponse)
def univive_application_post(body: UniviveApplicationRequest) -> UniviveApplicationResponse:
    return _univive_application(body.ref_id)


@app.get("/univive/application/{ref_id}", response_model=UniviveApplicationResponse)
def univive_application_get(ref_id: str) -> UniviveApplicationResponse:
    return _univive_application(ref_id)


def _univive_application(ref_id: str) -> UniviveApplicationResponse:
    try:
        ref_id = validate_univive_ref_id(ref_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        result = run_univive(ref_id=ref_id, keep_open=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not result.success:
        raise HTTPException(status_code=500, detail=result.message)

    application = None
    if result.student_details:
        application = UniviveApplicationDetails(**result.student_details)

    return UniviveApplicationResponse(
        success=True,
        ref_id=ref_id,
        message=result.message,
        final_url=result.final_url,
        application=application,
    )


def main() -> None:
    import uvicorn

    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    uvicorn.run("src.api:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
