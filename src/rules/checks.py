import re
from src.extractors.schemas import ApplicantExtraction
from src.rules.models import RuleFlag

def _tokens(name: str) -> list[str]:
    return [t for t in re.sub(r"[^a-z\s]", " ", name.lower()).split() if t]

def names_match(name_a: str, name_b: str) -> bool:
    ta, tb = _tokens(name_a), _tokens(name_b)
    if not ta or not tb:
        return False
    # Exact token set handles order swaps ("Verma Rohan" == "Rohan Verma")
    if set(ta) == set(tb):
        return True
    # Last name must match; first token can be an initial ("r" vs "rohan")
    if ta[-1] == tb[-1] and (ta[0][0] == tb[0][0]):
        if len(ta[0]) == 1 or len(tb[0]) == 1:
            return True
    return False

def check_name_match(ext: ApplicantExtraction) -> list[RuleFlag]:
    flags: list[RuleFlag] = []
    id_name = str(ext.applicant_name.value or "")
    for slip in ext.salary_slips:
        slip_name = str(slip.employee_name.value or "")
        if not names_match(id_name, slip_name):
            flags.append(RuleFlag(
                rule_id="RULE_01_NAME_MISMATCH",
                severity="HIGH",
                message=f"ID name '{id_name}' does not match payslip {slip.month} name '{slip_name}'.",
                evidence={
                    "id_name": id_name,
                    "id_doc": ext.applicant_name.source_doc,
                    "id_page": ext.applicant_name.page,
                    "slip_name": slip_name,
                    "slip_doc": slip.employee_name.source_doc,
                    "slip_page": slip.employee_name.page,
                },
            ))
    return flags

def check_salary_vs_bank(ext: ApplicantExtraction, tolerance: float = 0.02) -> list[RuleFlag]:
    flags: list[RuleFlag] = []
    for slip, credit in zip(ext.salary_slips, ext.salary_credits):
        slip_amt = float(slip.net_salary.value or 0.0)
        if slip_amt <= 0:
            continue
        diff_pct = abs(slip_amt - credit.amount) / slip_amt
        if diff_pct > tolerance:
            flags.append(RuleFlag(
                rule_id="RULE_02_SALARY_MISMATCH",
                severity="HIGH",
                message=f"{slip.month}: slip net pay {slip_amt:.0f} differs from bank credit {credit.amount:.0f} ({diff_pct:.1%}).",
                evidence={
                    "month": slip.month,
                    "slip_amount": slip_amt,
                    "bank_amount": credit.amount,
                    "diff_pct": round(diff_pct, 4),
                    "slip_doc": slip.net_salary.source_doc,
                    "bank_doc": credit.source_doc,
                    "bank_date": credit.credit_date,
                },
            ))
    return flags

def check_salary_jump(ext: ApplicantExtraction, max_jump_pct: float = 0.25) -> list[RuleFlag]:
    flags: list[RuleFlag] = []
    credits = ext.salary_credits
    for prev, curr in zip(credits, credits[1:]):
        if prev.amount <= 0:
            continue
        change_pct = abs(curr.amount - prev.amount) / prev.amount
        if change_pct > max_jump_pct:
            flags.append(RuleFlag(
                rule_id="RULE_03_SALARY_JUMP",
                severity="MEDIUM",
                message=f"Salary credit jumped {change_pct:.1%} from {prev.credit_date} ({prev.amount:.0f}) to {curr.credit_date} ({curr.amount:.0f}).",
                evidence={
                    "prev_date": prev.credit_date,
                    "prev_amount": prev.amount,
                    "curr_date": curr.credit_date,
                    "curr_amount": curr.amount,
                    "change_pct": round(change_pct, 4),
                    "bank_doc": curr.source_doc,
                },
            ))
    return flags

def check_employer_match(ext: ApplicantExtraction) -> list[RuleFlag]:
    flags: list[RuleFlag] = []
    for slip, credit in zip(ext.salary_slips, ext.salary_credits):
        emp = " ".join(_tokens(str(slip.employer.value or "")))
        narration = " ".join(_tokens(credit.narration))
        if emp and emp not in narration:
            flags.append(RuleFlag(
                rule_id="RULE_04_EMPLOYER_MISMATCH",
                severity="HIGH",
                message=f"{slip.month}: slip employer '{slip.employer.value}' not found in bank narration '{credit.narration}'.",
                evidence={
                    "month": slip.month,
                    "slip_employer": slip.employer.value,
                    "bank_narration": credit.narration,
                    "slip_doc": slip.employer.source_doc,
                    "bank_doc": credit.source_doc,
                },
            ))
    return flags

from datetime import date

def _parse_iso_date(raw: str) -> date | None:
    try:
        return date.fromisoformat(raw.strip())
    except Exception:
        return None

def check_date_logic(ext: ApplicantExtraction, reference_date: date | None = None, max_age_days: int = 180) -> list[RuleFlag]:
    ref = reference_date or date.today()
    flags: list[RuleFlag] = []
    dates: list[tuple[str, date]] = []
    for credit in ext.salary_credits:
        parsed = _parse_iso_date(credit.credit_date)
        if not parsed:
            flags.append(RuleFlag("RULE_05_DATE_LOGIC", "HIGH", f"Unparseable credit date '{credit.credit_date}'.", {"date": credit.credit_date}))
            continue
        if parsed > ref:
            flags.append(RuleFlag("RULE_05_DATE_LOGIC", "HIGH", f"Future-dated credit {parsed} > {ref}.", {"date": str(parsed), "ref": str(ref)}))
        elif (ref - parsed).days > max_age_days:
            flags.append(RuleFlag("RULE_05_DATE_LOGIC", "MEDIUM", f"Stale credit {parsed} (> {max_age_days} days old).", {"date": str(parsed), "ref": str(ref)}))
        dates.append((credit.credit_date, parsed))
    for (_, prev_d), (_, curr_d) in zip(dates, dates[1:]):
        if curr_d < prev_d:
            flags.append(RuleFlag("RULE_05_DATE_LOGIC", "MEDIUM", f"Credits out of order: {prev_d} then {curr_d}.", {"prev": str(prev_d), "curr": str(curr_d)}))
    return flags

def check_dob_age(ext: ApplicantExtraction, reference_date: date | None = None) -> list[RuleFlag]:
    ref = reference_date or date.today()
    raw_dob = str(ext.dob.value or "")
    dob = _parse_iso_date(raw_dob)
    if not dob:
        return [RuleFlag("RULE_06_DOB_MISMATCH", "HIGH", f"Invalid or missing DOB '{raw_dob}'.", {"dob": raw_dob, "doc": ext.dob.source_doc})]
    age = (ref - dob).days / 365.25
    if age < 18 or age > 75:
        return [RuleFlag("RULE_06_DOB_MISMATCH", "HIGH", f"Applicant age {age:.1f} outside 18-75 range.", {"dob": str(dob), "age": round(age, 1)})]
    return []

def check_missing_and_duplicate_slips(ext: ApplicantExtraction, expected_count: int = 3) -> list[RuleFlag]:
    flags: list[RuleFlag] = []
    if len(ext.salary_slips) < expected_count:
        flags.append(RuleFlag(
            "RULE_07_MISSING_SLIP",
            "HIGH",
            f"Expected {expected_count} salary slips, found {len(ext.salary_slips)}.",
            {"expected": expected_count, "found": len(ext.salary_slips)},
        ))
    seen: set[str] = set()
    for slip in ext.salary_slips:
        if slip.month in seen:
            flags.append(RuleFlag(
                "RULE_08_DUPLICATE_MONTH",
                "HIGH",
                f"Duplicate salary slip month detected: {slip.month}.",
                {"month": slip.month, "doc": slip.net_salary.source_doc},
            ))
        seen.add(slip.month)
    return flags

def run_all_rules(ext: ApplicantExtraction, reference_date: date | None = None) -> list[RuleFlag]:
    flags: list[RuleFlag] = []
    flags.extend(check_name_match(ext))
    flags.extend(check_salary_vs_bank(ext))
    flags.extend(check_salary_jump(ext))
    flags.extend(check_employer_match(ext))
    flags.extend(check_date_logic(ext, reference_date=reference_date))
    flags.extend(check_dob_age(ext, reference_date=reference_date))
    flags.extend(check_missing_and_duplicate_slips(ext))
    return flags
