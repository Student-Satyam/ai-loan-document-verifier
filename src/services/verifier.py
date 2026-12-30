from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from src.explain.explainer import explain_flag
from src.extractors.gemini_extractor import extract_case
from src.rules.checks import run_all_rules

DB_PATH = Path("audit.db")
CASES_ROOT = Path("data/synthetic/cases")
VALID_DECISIONS = {"ACCEPT_FLAG", "OVERRIDE_FLAG"}


def init_db(db_path: Path = DB_PATH) -> None:
    with sqlite3.connect(db_path) as conn:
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


def verify_case_local(
    case_id: str,
    use_llm_explanations: bool = True,
    cases_root: Path = CASES_ROOT,
) -> dict:
    case_dir = cases_root / case_id
    if not case_dir.exists():
        raise FileNotFoundError(f"Case {case_id} not found.")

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


def record_audit_local(
    case_id: str,
    rule_id: str,
    decision: str,
    reviewer_note: str,
    db_path: Path = DB_PATH,
) -> dict:
    if decision not in VALID_DECISIONS:
        raise ValueError("decision must be ACCEPT_FLAG or OVERRIDE_FLAG")
    init_db(db_path)
    ts = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO audit_decisions (case_id, rule_id, decision, reviewer_note, created_at) VALUES (?, ?, ?, ?, ?)",
            (case_id, rule_id, decision, reviewer_note, ts),
        )
        row_id = cur.lastrowid
    return {"id": row_id, "status": "recorded", "created_at": ts}


def list_audit_local(case_id: str, db_path: Path = DB_PATH) -> dict:
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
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
