from pydantic import BaseModel, Field

class FieldEvidence(BaseModel):
    value: str | float | int | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    source_doc: str
    page: int = Field(ge=1)
    raw_snippet: str = ""

class SalaryCredit(BaseModel):
    credit_date: str
    amount: float
    narration: str
    confidence: float = Field(ge=0.0, le=1.0)
    source_doc: str
    page: int = Field(ge=1)

class SalarySlipRecord(BaseModel):
    month: str
    employer: FieldEvidence
    employee_name: FieldEvidence
    net_salary: FieldEvidence

class ApplicantExtraction(BaseModel):
    case_id: str
    applicant_name: FieldEvidence
    dob: FieldEvidence
    salary_slips: list[SalarySlipRecord] = Field(default_factory=list)
    salary_credits: list[SalaryCredit] = Field(default_factory=list)
    needs_human_review: bool = False
    review_reasons: list[str] = Field(default_factory=list)
