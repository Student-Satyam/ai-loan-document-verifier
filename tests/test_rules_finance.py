from src.extractors.schemas import ApplicantExtraction, FieldEvidence, SalaryCredit, SalarySlipRecord
from src.rules.checks import check_employer_match, check_salary_jump, check_salary_vs_bank

def _sample_ext(bank_amt=60000, prev_amt=60000, narration="SALARY CREDIT Northstar Labs Pvt Ltd"):
    return ApplicantExtraction(
        case_id="TEST-1",
        applicant_name=FieldEvidence(value="Rohan Verma", confidence=0.95, source_doc="id_proof.txt", page=1),
        dob=FieldEvidence(value="1995-05-10", confidence=0.95, source_doc="id_proof.txt", page=1),
        salary_slips=[
            SalarySlipRecord(
                month="2026-09",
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
        ],
        salary_credits=[
            SalaryCredit(credit_date="2026-09-28", amount=prev_amt, narration=narration, confidence=0.95, source_doc="bank_statement.txt", page=1),
            SalaryCredit(credit_date="2026-10-28", amount=bank_amt, narration=narration, confidence=0.95, source_doc="bank_statement.txt", page=1),
        ],
    )

def test_salary_match_clean():
    assert check_salary_vs_bank(_sample_ext(bank_amt=60000)) == []

def test_salary_shortfall_flagged():
    flags = check_salary_vs_bank(_sample_ext(bank_amt=39000))
    assert len(flags) == 1 and flags[0].rule_id == "RULE_02_SALARY_MISMATCH"

def test_salary_jump_flagged():
    flags = check_salary_jump(_sample_ext(prev_amt=60000, bank_amt=108000))
    assert len(flags) == 1 and flags[0].rule_id == "RULE_03_SALARY_JUMP"

def test_employer_mismatch_flagged():
    flags = check_employer_match(_sample_ext(narration="SALARY CREDIT Apex Global Corp"))
    assert len(flags) == 2 and flags[0].rule_id == "RULE_04_EMPLOYER_MISMATCH"
