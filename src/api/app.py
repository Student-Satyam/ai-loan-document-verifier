from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from src.services.verifier import (
    init_db,
    list_audit_local,
    record_audit_local,
    verify_case_local,
)

app = FastAPI(title="AI Loan Document Verifier API")


class AuditDecisionIn(BaseModel):
    case_id: str
    rule_id: str
    decision: str          # "ACCEPT_FLAG" | "OVERRIDE_FLAG"
    reviewer_note: str


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.post("/verify/{case_id}")
def verify_case(case_id: str, use_llm_explanations: bool = True) -> dict:
    try:
        return verify_case_local(case_id, use_llm_explanations=use_llm_explanations)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/audit")
def record_audit(payload: AuditDecisionIn) -> dict:
    try:
        return record_audit_local(
            payload.case_id,
            payload.rule_id,
            payload.decision,
            payload.reviewer_note,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/audit/{case_id}")
def list_audit(case_id: str) -> dict:
    return list_audit_local(case_id)