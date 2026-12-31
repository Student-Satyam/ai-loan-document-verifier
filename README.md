PowerShell
@"
# AI Loan Document Verifier

An end-to-end, **human-in-the-loop** loan document verification system built with **Python 3.13**, **Gemini API**, **deterministic Python rules**, **FastAPI**, **Streamlit**, **SQLite**, **Docker Compose**, and **GitHub Actions CI**.

> **Policy:** \`HUMAN_REVIEW_ONLY_NO_AUTO_APPROVAL\` — the system flags discrepancies and records reviewer decisions; it never auto-approves loans.

**Live Demo:** https://ai-loan-document-verifier-dum3ub3kv6gk9enbkx7inm.streamlit.app/
*(Runs in standalone in-process mode with zero FastAPI wake-up delay.)*

---

## Architecture

- **Shared Verification Service (\`src/services/verifier.py\`):** Single source of truth used by both Streamlit Cloud (in-process) and FastAPI. Handles root-anchored case resolution, extraction, rule evaluation, and SQLite audit logging.
- **Extraction (\`src/extractors/gemini_extractor.py\`):** Extracts structured fields from loan documents using the Google GenAI SDK.
- **Deterministic Rules Engine (\`src/rules/checks.py\`):** Cross-checks identity, DOB, salary, and bank credits deterministically.
- **Explanations (\`src/explain/explainer.py\`):** Optional LLM-generated explanations for triggered flags.
- **Human-in-the-Loop Audit Log (\`audit.db\`):** Records \`ACCEPT_FLAG\` / \`OVERRIDE_FLAG\` decisions with reviewer notes and UTC timestamps.
- **Two Deployment Modes:**
  - **Streamlit Community Cloud:** Standalone UI (\`src/ui/app.py\`) with 4 curated demo cases (\`DEMO-CLEAN-01\`, \`DEMO-DOB-02\`, \`DEMO-SALARY-03\`, \`DEMO-TRICKY-04\`) and a custom document paste fallback. *(Note: \`audit.db\` is ephemeral on Cloud restarts.)*
  - **Docker Compose:** Split \`api\` (\`:8000\`) + \`ui\` (\`:8501\`) containers with a volume-mounted persistent \`audit.db\`.

---

## Quickstart

### Option A: Streamlit Community Cloud (No API Wake-Up)
1. Set **Main file path** to \`src/ui/app.py\`.
2. Add \`GEMINI_API_KEY = "your-key"\` in **Settings → Secrets**.
3. Open the app and select any \`DEMO-*\` case to run verification and record audit decisions.

### Option B: Docker Compose (FastAPI + Streamlit)
\`\`\`bash
docker compose up --build
\`\`\`
- FastAPI: \`http://localhost:8000/docs\`
- Streamlit UI: \`http://localhost:8501\`

### Option C: Local Tests
\`\`\`bash
pytest -q
\`\`\`
All deterministic unit tests run automatically in GitHub Actions (\`.github/workflows/ci.yml\`).

---

## 60-Case Synthetic Evaluation Summary

Evaluated across 3 chunks (\`0:20\`, \`20:40\`, \`40:60\`):
- **Completed:** 53 / 60 cases (transient \`503 UNAVAILABLE\` API spikes observed on remaining cases)
- **Clean False-Alarm Rate:** \`0.0\`
- **Tricky-Valid Flagged Rate:** \`0.6\`
- **Rule Recall:** \`1.0\` for rules 1–5, 7, and 8
- **Average Latency:** ~7.2s per case
- **Known Gap:** \`RULE_06_DOB_MISMATCH\` cross-document comparison edge cases flagged for follow-up hardening

---

## Project Structure

\`\`\`text
.github/workflows/ci.yml   # GitHub Actions pytest workflow
data/demo_cases/           # Tracked demo fixtures for Cloud UI
src/
  api/app.py               # FastAPI endpoints (/verify, /audit)
  explain/explainer.py     # Optional LLM flag explanations
  extractors/              # Gemini extraction client
  rules/checks.py          # Deterministic verification rules
  services/verifier.py     # Shared in-process + API service layer
  ui/app.py                # Standalone Streamlit frontend
tests/                     # Pytest suite + conftest.py
Dockerfile                 # Container image definition
docker-compose.yml         # Split API + UI local stack
