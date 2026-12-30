from dataclasses import dataclass, asdict
import json
import random
from pathlib import Path

FAKE_NAMES = [
    "Rohan Verma", "Ananya Sharma", "Vikram Nair", "Priya Kulkarni",
    "Arjun Mehta", "Sneha Iyer", "Karan Kapoor", "Neha Joshi",
]
FAKE_EMPLOYERS = [
    "Northstar Labs Pvt Ltd", "BluePeak Systems", "ClearLedger Tech",
    "HarborGrid Analytics", "Verdant Cloud India",
]

@dataclass
class CaseSpec:
    case_id: str
    bucket: str          # "clean" | "mismatch" | "tricky_valid"
    scenario: str        # e.g. "ok", "name_swap", "salary_jump", "late_credit"
    applicant_name: str
    dob: str
    employer: str
    monthly_salary: int
    account_masked: str  # e.g. "XXXX1042"

def build_case_specs(total: int = 60, seed: int = 42) -> list[CaseSpec]:
    rng = random.Random(seed)
    scenarios = (
        [("clean", "ok")] * 20
        + [("mismatch", s) for s in (
            ["name_mismatch", "salary_shortfall", "salary_jump", "employer_mismatch",
             "stale_date", "future_date", "dob_mismatch", "missing_slip", "duplicate_month"] * 4
        )[:30]]
        + [("tricky_valid", s) for s in (
            ["initials", "late_credit", "employer_change", "name_swap"] * 3
        )[:10]]
    )
    specs: list[CaseSpec] = []
    for i, (bucket, scenario) in enumerate(scenarios[:total], start=1):
        name = FAKE_NAMES[i % len(FAKE_NAMES)]
        emp = FAKE_EMPLOYERS[i % len(FAKE_EMPLOYERS)]
        salary = rng.choice([45000, 60000, 75000, 90000, 110000])
        dob = f"{rng.randint(1988, 1999)}-{rng.randint(1,12):02d}-{rng.randint(1,28):02d}"
        specs.append(CaseSpec(
            case_id=f"CASE-{i:03d}",
            bucket=bucket,
            scenario=scenario,
            applicant_name=name,
            dob=dob,
            employer=emp,
            monthly_salary=salary,
            account_masked=f"XXXX{rng.randint(1000, 9999)}",
        ))
    return specs

if __name__ == "__main__":
    out = Path("data/synthetic/manifest.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    specs = [asdict(s) for s in build_case_specs()]
    out.write_text(json.dumps(specs, indent=2), encoding="utf-8")
    print(f"Wrote {len(specs)} synthetic case specs to {out}")
