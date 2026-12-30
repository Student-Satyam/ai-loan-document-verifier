from collections import defaultdict
from datetime import date
import json
from pathlib import Path
import time
from src.extractors.gemini_extractor import extract_case
from src.rules.checks import run_all_rules

SCENARIO_TO_RULE = {
    "name_mismatch": "RULE_01_NAME_MISMATCH",
    "salary_shortfall": "RULE_02_SALARY_MISMATCH",
    "salary_jump": "RULE_03_SALARY_JUMP",
    "employer_mismatch": "RULE_04_EMPLOYER_MISMATCH",
    "stale_date": "RULE_05_DATE_LOGIC",
    "future_date": "RULE_05_DATE_LOGIC",
    "dob_mismatch": "RULE_06_DOB_MISMATCH",
    "missing_slip": "RULE_07_MISSING_SLIP",
    "duplicate_month": "RULE_08_DUPLICATE_MONTH",
}

def main(start: int = 0, end: int | None = None, sleep_sec: float = 2.0, ref_date: date = date(2026, 12, 1)) -> None:
    manifest = json.loads(Path("data/synthetic/manifest.json").read_text(encoding="utf-8"))
    batch = manifest[start:end]

    cases_root = Path("data/synthetic/cases")
    clean_total = clean_false_alarms = tricky_total = tricky_flagged = name_correct = name_total = 0
    durations: list[float] = []
    rule_tp = defaultdict(int)
    rule_fn = defaultdict(int)
    failures: list[dict] = []

    for spec in batch:
        cid, bucket, scenario = spec["case_id"], spec["bucket"], spec["scenario"]
        print(f"Checking {cid} ({bucket}/{scenario})...")
        t0 = time.perf_counter()
        try:
            ext = extract_case(cases_root / cid, cid)
            flags = run_all_rules(ext, reference_date=ref_date)
        except Exception as exc:
            failures.append({"case_id": cid, "bucket": bucket, "scenario": scenario, "error": str(exc)})
            time.sleep(sleep_sec)
            continue
        durations.append(time.perf_counter() - t0)

        name_total += 1
        if (ext.applicant_name.value or "").strip().lower() == spec["applicant_name"].strip().lower():
            name_correct += 1

        flag_ids = {f.rule_id for f in flags}
        if bucket == "clean":
            clean_total += 1
            if flag_ids:
                clean_false_alarms += 1
                failures.append({"case_id": cid, "bucket": bucket, "scenario": scenario, "flags": sorted(flag_ids), "reason": "False alarm"})
        elif bucket == "tricky_valid":
            tricky_total += 1
            if flag_ids:
                tricky_flagged += 1
        elif bucket == "mismatch":
            expected_rule = SCENARIO_TO_RULE.get(scenario)
            if expected_rule:
                if expected_rule in flag_ids:
                    rule_tp[expected_rule] += 1
                else:
                    rule_fn[expected_rule] += 1
                    failures.append({"case_id": cid, "bucket": bucket, "scenario": scenario, "expected": expected_rule, "flags": sorted(flag_ids), "reason": "Missed mismatch"})
        time.sleep(sleep_sec)

    recalls = {r: round(rule_tp[r] / (rule_tp[r] + rule_fn[r]), 3) for r in sorted(set(rule_tp) | set(rule_fn))}
    report = {
        "range": f"{start}:{end}",
        "cases_evaluated": len(durations),
        "clean_false_alarm_rate": round(clean_false_alarms / clean_total, 3) if clean_total else None,
        "tricky_valid_flagged_rate": round(tricky_flagged / tricky_total, 3) if tricky_total else None,
        "applicant_name_exact_match_acc": round(name_correct / name_total, 3) if name_total else None,
        "avg_seconds_per_case": round(sum(durations) / len(durations), 2) if durations else None,
        "per_rule_recall": recalls,
        "failure_examples": failures[:10],
    }
    out = Path(f"data/synthetic/eval_{start}_{end}.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
