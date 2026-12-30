import os
import httpx
import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[2])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from src.services.verifier import (
    list_audit_local,
    record_audit_local,
    verify_case_local,
)

API_URL = os.getenv("API_URL", "").rstrip("/")


def run_verify(case_id: str, use_llm_explanations: bool = True) -> tuple[dict, str]:
    if API_URL:
        try:
            resp = httpx.post(
                f"{API_URL}/verify/{case_id}",
                params={"use_llm_explanations": use_llm_explanations},
                timeout=30.0,
            )
            resp.raise_for_status()
            return resp.json(), f"FastAPI ({API_URL})"
        except httpx.HTTPError:
            pass
    return verify_case_local(case_id, use_llm_explanations=use_llm_explanations), "In-process (no wake-up)"


def save_audit(case_id: str, rule_id: str, decision: str, reviewer_note: str) -> dict:
    if API_URL:
        try:
            resp = httpx.post(
                f"{API_URL}/audit",
                json={
                    "case_id": case_id,
                    "rule_id": rule_id,
                    "decision": decision,
                    "reviewer_note": reviewer_note,
                },
                timeout=15.0,
            )
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError:
            pass
    return record_audit_local(case_id, rule_id, decision, reviewer_note)


def load_audit(case_id: str) -> dict:
    if API_URL:
        try:
            resp = httpx.get(f"{API_URL}/audit/{case_id}", timeout=15.0)
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError:
            pass
    return list_audit_local(case_id)