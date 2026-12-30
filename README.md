# AI Loan Document Verifier

Multi-document reasoning agent for fintech/lending that cross-checks an applicant's ID proof, 3 months of salary slips, and bank statement.

## Core Architecture Rule
- **Deterministic Python rules** perform all consistency checks (unit-tested with pytest).
- **LLM (Gemini)** is used **only** to: (1) extract fields into a fixed Pydantic schema, and (2) explain each flagged mismatch in plain language with evidence citations.
- The system **never approves or rejects** an application — it flags discrepancies for a human underwriter.

## Tech Stack (Free Tools)
- Python 3.13, Pydantic, FastAPI, Streamlit, Pytest
- Gemini API (free tier)
- Docker & GitHub Actions CI/CD

## Build Status
- [ ] Phase 1: Project setup & repo skeleton
- [ ] Phase 2: Synthetic data generator (60 cases)
- [ ] Phase 3: Extraction pipeline (Pydantic + confidence + page citations)
- [ ] Phase 4: 8 deterministic rule checks + pytest unit tests
- [ ] Phase 5: LLM explanation layer (evidence-only)
- [ ] Phase 6: Underwriter UI (Streamlit) + FastAPI + audit log
- [ ] Phase 7: Evaluation on 60 cases
- [ ] Phase 8: Docker, CI/CD, polish & safety write-up
- [ ] Phase 9: Resume bullets & interview prep
