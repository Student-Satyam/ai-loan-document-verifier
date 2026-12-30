from dataclasses import dataclass, field

@dataclass
class RuleFlag:
    rule_id: str
    severity: str          # "HIGH" | "MEDIUM"
    message: str
    evidence: dict = field(default_factory=dict)
