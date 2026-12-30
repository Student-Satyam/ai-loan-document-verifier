from datetime import date
from src.extractors.schemas import ApplicantExtraction, FieldEvidence, SalaryCredit, SalarySlipRecord
from src.rules.checks import check_date_logic, check_dob_age, check_missing_and_duplicate_slips, run_all_rules

def _base_ext(slips=None, credits=None, dob="1995-05-10"):
    if slips is None:
        slips = [
            SalarySlipRecord(
                month=f"2026-0{i}",
                employer=FieldEvidence(value="Northstar Labs Pvt Ltd", confidence=0.95, source_doc=f"slip_m{i}.png", page=1),
                employee_name=FieldEvidence(value="Rohan Verma", confidence=0.95, source_doc=f"slip_m{i}.png", page=1),
                net_salary=FieldEvidence(value=60000, confidence=0.95, source_doc=f"slip_m{i}.png", page=1),
            )
            for i in (1, 2, 3)
        ]
    if credits is None:
        credits = [
            SalaryCredit(credit_date=d, amount=60000, narration="SALARY CREDIT Northstar Labs Pvt Ltd", confidence=0.95, source_doc="bank_statement.txt", page=1)
            for d in ("2026-09-28", "2026-10-28", "2026-11-28")
        ]
    return ApplicantExtraction(
        case_id="TEST-2",
        applicant_name=FieldEvidence(value="Rohan Verma", confidence=0.95, source_doc="id_proof.txt", page=1),
        dob=FieldEvidence(value=dob, confidence=0.95, source_doc="id_proof.txt", page=1),
        salary_slips=slips,
        salary_credits=credits,
    )

def test_future_and_stale_dates():
    ref = date(2026, 12, 1)
    ext = _base_ext(credits=[
        SalaryCredit(credit_date="2024-01-15", amount=60000, narration="SALARY CREDIT Northstar Labs Pvt Ltd", confidence=0.95, source_doc="bank_statement.txt", page=1),
        SalaryCredit(credit_date="2027-06-15", amount=60000, narration="SALARY CREDIT Northstar Labs Pvt Ltd", confidence=0.95, source_doc="bank_statement.txt", page=1),
    ])
    ids = {f.rule_id for f in check_date_logic(ext, reference_date=ref)}
    assert "RULE_05_DATE_LOGIC" in ids

def test_dob_underage():
    assert check_dob_age(_base_ext(dob="2015-01-01"), reference_date=date(2026, 12, 1))[0].rule_id == "RULE_06_DOB_MISMATCH"

def test_missing_and_duplicate_slips():
    slips = [
        SalarySlipRecord(
            month="2026-10",
            employer=FieldEvidence(value="Northstar Labs Pvt Ltd", confidence=0.95, source_doc="slip_m1.png", page=1),
            employee_name=FieldEvidence(value="Rohan Verma", confidence=0.95, source_doc="slip_m1.png", page=1),
            net_salary=FieldEvidence(value=60000, confidence=0.95, source_doc="slip_m1.png", page=1),
        ),
        SalarySlipRecord(
            month="2026-10",
            employer=FieldEvidence(value="Northstar Labs Pvt Ltd", confidence=0.95, source_doc="slip_m2.png", page=1),
            employee_name=FieldEvidence(value="Rohan Verma", confidence=0.95, source_doc="slip_m2.png", page=1),
            net_salary=FieldEvidence(value=60000, confidence=0.95, source_doc="slip_m2.png", page=1),
        ),
    ]
    ids = {f.rule_id for f in check_missing_and_duplicate_slips(_base_ext(slips=slips))}
    assert ids == {"RULE_07_MISSING_SLIP", "RULE_08_DUPLICATE_MONTH"}

def test_clean_run_all_rules():
    assert run_all_rules(_base_ext(), reference_date=date(2026, 12, 1)) == []
