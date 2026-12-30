from dataclasses import dataclass
import json
import os
from google import genai
from google.genai import types
from src.rules.models import RuleFlag

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

@dataclass
class ExplainedFlag:
    rule_id: str
    severity: str
    explanation: str
    evidence: dict
    grounded_fallback: bool = False

def explain_flag(flag: RuleFlag, use_llm: bool = True) -> ExplainedFlag:
    if not flag.evidence:
        return ExplainedFlag(
            rule_id=flag.rule_id,
            severity=flag.severity,
            explanation=f"{flag.message} (No structured evidence attached; requires manual check.)",
            evidence={},
            grounded_fallback=True,
        )

    fallback_text = f"{flag.message} Evidence: {json.dumps(flag.evidence, sort_keys=True)}"
    api_key = os.getenv("GEMINI_API_KEY")
    if not use_llm or not api_key:
        return ExplainedFlag(
            rule_id=flag.rule_id,
            severity=flag.severity,
            explanation=fallback_text,
            evidence=flag.evidence,
            grounded_fallback=True,
        )

    client = genai.Client(api_key=api_key)
    prompt = (
        "You are assisting a human loan underwriter. Rewrite this flagged mismatch into 1-2 clear sentences. "
        "Rules: use ONLY facts and numbers in the provided evidence; do NOT invent policy rulings, fraud accusations, "
        "or approval/rejection advice.\n"
        f"Rule: {flag.rule_id} ({flag.severity})\n"
        f"Summary: {flag.message}\n"
        f"Evidence JSON: {json.dumps(flag.evidence, sort_keys=True)}"
    )

    try:
        resp = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.0),
        )
        text = (resp.text or "").strip()
        if not text:
            return ExplainedFlag(flag.rule_id, flag.severity, fallback_text, flag.evidence, grounded_fallback=True)
        return ExplainedFlag(flag.rule_id, flag.severity, text, flag.evidence, grounded_fallback=False)
    except Exception:
        return ExplainedFlag(flag.rule_id, flag.severity, fallback_text, flag.evidence, grounded_fallback=True)
