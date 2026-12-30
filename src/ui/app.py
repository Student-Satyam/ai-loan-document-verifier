import json
import os
from pathlib import Path
import httpx
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
CASES_ROOT = Path("data/synthetic/cases")

st.set_page_config(page_title="Loan Document Verifier - Underwriter", layout="wide")
st.title("AI Loan Document Verifier (Human-in-the-Loop)")
st.caption("Advisory only: flags mismatches with evidence. Never approves or rejects applications.")

case_ids = sorted(p.name for p in CASES_ROOT.iterdir() if p.is_dir()) if CASES_ROOT.exists() else ["CASE-001"]
case_id = st.selectbox("Select synthetic case", case_ids)
use_llm = st.checkbox("Use LLM explanations (evidence-grounded)", value=True)

if st.button("Run Verification"):
    with httpx.Client(timeout=60.0) as client:
        resp = client.post(f"{API_URL}/verify/{case_id}", params={"use_llm_explanations": use_llm})
        resp.raise_for_status()
        st.session_state["verify_result"] = resp.json()

result = st.session_state.get("verify_result")
if result and result.get("case_id") == case_id:
    st.write(f"**Needs human review:** {result['needs_human_review']} | **Flags:** {result['flag_count']}")
    for r in result.get("review_reasons", []):
        st.warning(r)

    for idx, flag in enumerate(result.get("flags", [])):
        st.subheader(f"{flag['rule_id']} ({flag['severity']})")
        st.write(flag["explanation"])
        st.code(json.dumps(flag["evidence"], indent=2), language="json")

        decision = st.selectbox("Decision", ["ACCEPT_FLAG", "OVERRIDE_FLAG"], key=f"dec_{case_id}_{idx}")
        note = st.text_input("Reviewer note", key=f"note_{case_id}_{idx}")
        if st.button("Save Audit Decision", key=f"save_{case_id}_{idx}"):
            with httpx.Client(timeout=15.0) as client:
                r = client.post(
                    f"{API_URL}/audit",
                    json={"case_id": case_id, "rule_id": flag["rule_id"], "decision": decision, "reviewer_note": note or "Reviewed"},
                )
                r.raise_for_status()
                st.success(f"Saved audit #{r.json()['id']}")

if st.button("Load Audit History"):
    with httpx.Client(timeout=15.0) as client:
        hist = client.get(f"{API_URL}/audit/{case_id}").json()
    st.json(hist)
