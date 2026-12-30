from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from src.explain.explainer import explain_flag
from src.extractors.gemini_extractor import extract_case
from src.rules.checks import run_all_rules

DB_PATH = Path("audit.db")
CASES_ROOT = Path("data/synthetic/cases")

app = FastAPI(title="AI Loan Document Verifier API")

def _init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id TEXT NOT NULL,
                rule_id TEXT NOT NULL,
                decision TEXT NOT NULL,
                reviewer_note TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

class AuditDecisionIn(BaseModel):
    case_id: str
    rule_id: str
    decision: str          # "ACCEPT_FLAG" | "OVERRIDE_FLAG"
    reviewer_note: str

@app.on_event("startup")
def startup() -> None:
    _init_db()

@app.post("/verify/{case_id}")
def verify_case(case_id: str, use_llm_explanations: bool = True) -> dict:
    case_dir = CASES_ROOT / case_id
    if not case_dir.exists():
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    extraction = extract_case(case_dir, case_id)
    flags = run_all_rules(extraction)
    explained = [explain_flag(f, use_llm=use_llm_explanations).__dict__ for f in flags]

    return {
        "case_id": case_id,
        "decision_policy": "HUMAN_REVIEW_ONLY_NO_AUTO_APPROVAL",
        "needs_human_review": extraction.needs_human_review,
        "review_reasons": extraction.review_reasons,
        "flag_count": len(explained),
        "flags": explained,
    }

@app.post("/audit")
def record_audit(payload: AuditDecisionIn) -> dict:
    if payload.decision not in {"ACCEPT_FLAG", "OVERRIDE_FLAG"}:
        raise HTTPException(status_code=400, detail="decision must be ACCEPT_FLAG or OVERRIDE_FLAG")
    _init_db()
    ts = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "INSERT INTO audit_decisions (case_id, rule_id, decision, reviewer_note, created_at) VALUES (?, ?, ?, ?, ?)",
            (payload.case_id, payload.rule_id, payload.decision, payload.reviewer_note, ts),
        )
        row_id = cur.lastrowid
    return {"id": row_id, "status": "recorded", "created_at": ts}

@app.get("/audit/{case_id}")
def list_audit(case_id: str) -> dict:
    _init_db()
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT id, rule_id, decision, reviewer_note, created_at FROM audit_decisions WHERE case_id = ? ORDER BY id DESC",
            (case_id,),
        ).fetchall()
    return {
        "case_id": case_id,
        "decisions": [
            {"id": r[0], "rule_id": r[1], "decision": r[2], "reviewer_note": r[3], "created_at": r[4]}
            for r in rows
        ],
    }
