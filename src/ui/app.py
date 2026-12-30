import os
import sys
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.services.verifier import (
    CASES_ROOT,
    list_audit_local,
    record_audit_local,
    verify_case_local,
)

st.set_page_config(
    page_title="AI Loan Document Verifier",
    layout="wide",
)


def get_gemini_api_key() -> str:
    try:
        if "GEMINI_API_KEY" in st.secrets:
            key = str(st.secrets["GEMINI_API_KEY"]).strip()
            if key:
                os.environ.setdefault("GEMINI_API_KEY", key)
                return key
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY", "").strip()


st.title("AI Loan Document Verifier")
st.caption("Standalone Streamlit mode (no FastAPI wake-up required). Docker/FastAPI remains available in src/api/app.py.")

api_key = get_gemini_api_key()
if not api_key:
    st.warning("GEMINI_API_KEY is not set yet. Add it in Streamlit Cloud Secrets or your environment to run live extraction.")

cases = sorted([p.name for p in CASES_ROOT.iterdir() if p.is_dir()]) if CASES_ROOT.exists() else []
if not cases:
    st.error(f"No synthetic cases found under {CASES_ROOT}.")
    st.stop()

col_left, col_right = st.columns([1, 2])

with col_left:
    selected_case = st.selectbox("Select Case", cases)
    use_llm_explanations = st.checkbox("Use LLM explanations", value=True)
    run_clicked = st.button("Verify Case", type="primary", use_container_width=True)

with col_right:
    if run_clicked:
        with st.spinner(f"Verifying {selected_case}..."):
            try:
                result = verify_case_local(selected_case, use_llm_explanations=use_llm_explanations)
                st.session_state["last_result"] = result
            except Exception as exc:
                st.error(f"Verification failed: {exc}")

    result = st.session_state.get("last_result")
    if result and result.get("case_id") == selected_case:
        st.subheader(f"Result: {selected_case}")
        st.write(
            {
                "decision_policy": result.get("decision_policy"),
                "needs_human_review": result.get("needs_human_review"),
                "flag_count": result.get("flag_count"),
            }
        )
        flags = result.get("flags", [])
        if flags:
            st.dataframe(flags, use_container_width=True)
        else:
            st.success("No rule flags triggered.")

st.divider()
st.subheader("Human-in-the-Loop Audit Log")

with st.form("audit_form"):
    rule_id = st.text_input("Rule ID", value="RULE_06_DOB_MISMATCH")
    decision = st.selectbox("Decision", ["ACCEPT_FLAG", "OVERRIDE_FLAG"])
    reviewer_note = st.text_input("Reviewer Note", value="Reviewed in Streamlit UI")
    submitted = st.form_submit_button("Record Decision")
    if submitted:
        record_audit_local(selected_case, rule_id, decision, reviewer_note)
        st.success("Audit decision saved.")

audit_data = list_audit_local(selected_case)
decisions = audit_data.get("decisions", [])
if decisions:
    st.dataframe(decisions, use_container_width=True)
else:
    st.info("No audit decisions recorded for this case yet.")
