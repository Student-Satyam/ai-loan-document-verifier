import json
import os
from pathlib import Path
from google import genai
from google.genai import types
from PIL import Image
from src.extractors.schemas import ApplicantExtraction

CONFIDENCE_THRESHOLD = 0.75
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

def extract_case(case_dir: Path, case_id: str, threshold: float = CONFIDENCE_THRESHOLD) -> ApplicantExtraction:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in environment.")

    client = genai.Client(api_key=api_key)
    contents: list = [
        f"Extract loan verification fields for {case_id} into the requested JSON schema. ALWAYS extract applicant_name and dob strictly from id_proof.txt (never from bank_statement.txt or salary slips, even if they disagree). "
        "Include confidence (0.0-1.0), source_doc, page (1-based), and raw_snippet for every field. "
        "Lower confidence when text is blurry, rotated, or ambiguous."
    ]

    for name in ("id_proof.txt", "bank_statement.txt"):
        p = case_dir / name
        if p.exists():
            contents.append(f"--- {name} (page 1) ---\n" + p.read_text(encoding="utf-8"))
        else:
            contents.append(f"--- {name} MISSING ---")

    for slip_path in sorted(case_dir.glob("slip_m*.png")):
        contents.append(f"Image file: {slip_path.name} (page 1)")
        contents.append(Image.open(slip_path))

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=contents,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ApplicantExtraction,
            temperature=0.0,
        ),
    )

    data = json.loads(response.text)
    extraction = ApplicantExtraction.model_validate(data)

    reasons: list[str] = list(extraction.review_reasons)
    for field_name, ev in (
        ("applicant_name", extraction.applicant_name),
        ("dob", extraction.dob),
    ):
        if ev.confidence < threshold:
            reasons.append(f"Low confidence on {field_name} ({ev.confidence:.2f})")

    for slip in extraction.salary_slips:
        for label, ev in (("employer", slip.employer), ("employee_name", slip.employee_name), ("net_salary", slip.net_salary)):
            if ev.confidence < threshold:
                reasons.append(f"Low confidence on {slip.month}.{label} ({ev.confidence:.2f})")

    if reasons:
        extraction.needs_human_review = True
        extraction.review_reasons = reasons

    return extraction


