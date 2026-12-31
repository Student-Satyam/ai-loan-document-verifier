import os
import sys
import tempfile
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.services.verifier import (
    list_audit_local,
    list_case_ids,
    record_audit_local,
    resolve_cases_root,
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

cases_root = resolve_cases_root()
cases = list_case_ids(cases_root)

col_left, col_right = st.columns([1, 2])

if cases:
    with col_left:
        selected_case = st.selectbox("Select Case", cases)
        use_llm_explanations = st.checkbox("Use LLM explanations", value=True)
        run_clicked = st.button("Verify Case", type="primary", use_container_width=True)

    with col_right:
        if run_clicked:
            with st.spinner(f"Verifying {selected_case}..."):
                try:
                    result = verify_case_local(
                        selected_case,
                        use_llm_explanations=use_llm_explanations,
                        cases_root=cases_root,
                    )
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
else:
    selected_case = "CUSTOM-UPLOAD"
    with col_left:
        st.info(f"No bundled cases found under {cases_root}. Paste documents to run a one-off check.")
        id_text = st.text_area("id_proof.txt", "DOC: SYNTH-ID\nNAME: Test User\nDOB: 1992-01-10", height=110)
        bank_text = st.text_area(
            "bank_statement.txt",
            "DOC: BANK\nHOLDER: Test User\nDOB: 1992-01-10\nMONTHLY_CREDIT: 75000",
            height=110,
        )
        slip_text = st.text_area(
            "salary_slip_01.txt",
            "DOC: SLIP\nEMPLOYEE: Test User\nNET_PAY: 75000",
            height=110,
        )
        use_llm_explanations = st.checkbox("Use LLM explanations", value=False)
        run_custom = st.button("Verify Custom Documents", type="primary", use_container_width=True)

    with col_right:
        if run_custom:
            with st.spinner(f"Verifying {selected_case}..."):
                try:
                    tmp_root = Path(tempfile.gettempdir()) / "verifier_uploads"
                    tmp_case = tmp_root / selected_case
                    tmp_case.mkdir(parents=True, exist_ok=True)
                    (tmp_case / "id_proof.txt").write_text(id_text, encoding="utf-8")
                    (tmp_case / "bank_statement.txt").write_text(bank_text, encoding="utf-8")
                    (tmp_case / "salary_slip_01.txt").write_text(slip_text, encoding="utf-8")
                    result = verify_case_local(
                        selected_case,
                        use_llm_explanations=use_llm_explanations,
                        cases_root=tmp_root,
                    )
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
