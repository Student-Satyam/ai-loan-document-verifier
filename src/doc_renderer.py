import json
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

def _render_slip_image(lines: list[str], out_path: Path, rng: random.Random, layout: int, messy: bool) -> None:
    img = Image.new("RGB", (760, 420), "white")
    draw = ImageDraw.Draw(img)
    y = 36 if layout == 0 else 64
    for line in lines:
        x = 40 if layout != 2 else (120 if "NET" in line else 40)
        draw.text((x, y), line, fill="black")
        y += 42
    if messy:
        angle = rng.choice([-4.0, 3.5, -2.5, 0.0])
        if angle:
            img = img.rotate(angle, expand=True, fillcolor="white")
        if rng.random() < 0.6:
            img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
    img.save(out_path)

def generate_docs(manifest_path: Path = Path("data/synthetic/manifest.json"), out_root: Path = Path("data/synthetic/cases")) -> None:
    specs = json.loads(manifest_path.read_text(encoding="utf-8"))
    rng = random.Random(42)
    months = ["2026-09", "2026-10", "2026-11"]

    for idx, spec in enumerate(specs):
        case_dir = out_root / spec["case_id"]
        case_dir.mkdir(parents=True, exist_ok=True)
        scenario = spec["scenario"]
        salary = spec["monthly_salary"]
        name = spec["applicant_name"]
        emp = spec["employer"]

        # ID proof (synthetic, masked)
        id_name = "R. Verma" if scenario == "initials" else ("Verma Rohan" if scenario == "name_swap" else ("Suresh Kumar" if scenario == "name_mismatch" else name))
        dob = "1990-01-01" if scenario == "dob_mismatch" else spec["dob"]
        (case_dir / "id_proof.txt").write_text(f"DOC: SYNTH-ID\nNAME: {id_name}\nDOB: {dob}\n", encoding="utf-8")

        # Bank statement (3 monthly credits)
        credits = [salary, salary, salary]
        if scenario == "salary_shortfall":
            credits[1] = int(salary * 0.65)
        elif scenario == "salary_jump":
            credits[2] = int(salary * 1.8)
        bank_emp = "Apex Global Corp" if scenario == "employer_mismatch" else emp
        dates = ["2026-09-28", "2026-10-28", "2026-11-28"]
        if scenario == "late_credit":
            dates[1] = "2026-11-06"
        elif scenario == "stale_date":
            dates = ["2024-01-15", "2024-02-15", "2024-03-15"]
        elif scenario == "future_date":
            dates[2] = "2027-06-15"

        bank_lines = [f"ACCT: {spec['account_masked']}", f"HOLDER: {name}", f"DOB: {spec['dob']}"]
        for m, dt, amt in zip(months, dates, credits):
            bank_lines.append(f"{dt} | SALARY CREDIT {bank_emp} | {amt}")
        (case_dir / "bank_statement.txt").write_text("\n".join(bank_lines) + "\n", encoding="utf-8")

        # Salary slips (3 months)
        slip_emp = "ClearLedger Tech" if scenario == "employer_change" else emp
        for m_i, m in enumerate(months):
            if scenario == "missing_slip" and m_i == 2:
                continue
            src_m = months[1] if (scenario == "duplicate_month" and m_i == 2) else m
            lines = [
                f"PAYSLIP - {src_m}",
                f"EMPLOYER: {slip_emp}",
                f"EMPLOYEE: {name}",
                f"NET PAY: {salary}",
            ]
            _render_slip_image(lines, case_dir / f"slip_m{m_i+1}.png", rng, layout=(idx + m_i) % 3, messy=(idx % 2 == 0))

    print(f"Rendered documents for {len(specs)} cases in {out_root}")

if __name__ == "__main__":
    generate_docs()
