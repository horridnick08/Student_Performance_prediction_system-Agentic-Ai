"""
=============================================================
  generate_dataset.py
  Student Performance Prediction System
  ---------------------------------------------------------
  Generates 1,000 realistic synthetic student records with
  academic, behavioral, and demographic features.
  The performance label (High / Medium / Low) is derived
  from a weighted formula so the data has learnable patterns.
=============================================================
"""

import os
import random
import numpy as np
import pandas as pd

# ── reproducibility ──────────────────────────────────────────
SEED = 42
random.seed(SEED)
np.random.seed(SEED)

NUM_STUDENTS = 1000

# ── realistic Indian first‑name pools ───────────────────────
MALE_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh",
    "Ayaan", "Krishna", "Ishaan", "Shaurya", "Atharva", "Advik", "Pranav",
    "Advaith", "Aarush", "Kabir", "Ritvik", "Dhruv", "Rohan", "Nikhil",
    "Rahul", "Amit", "Vikram", "Karan", "Manish", "Suresh", "Rajesh",
    "Deepak", "Ankur", "Mohit", "Gaurav", "Harsh", "Yash", "Dev",
]
FEMALE_NAMES = [
    "Ananya", "Diya", "Myra", "Sara", "Aadhya", "Isha", "Anika",
    "Kavya", "Riya", "Aisha", "Navya", "Siya", "Priya", "Meera",
    "Sneha", "Pooja", "Neha", "Kritika", "Tanvi", "Shruti", "Divya",
    "Pallavi", "Aarohi", "Tanya", "Simran", "Nandini", "Sakshi",
    "Bhavna", "Komal", "Jiya", "Anushka", "Avni", "Kiara", "Zara",
]
LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Singh", "Kumar", "Gupta", "Reddy",
    "Joshi", "Mehta", "Shah", "Rao", "Nair", "Iyer", "Mishra",
    "Chopra", "Malhotra", "Kapoor", "Bhat", "Desai", "Kulkarni",
]

# ── configurable distributions ───────────────────────────────
PARENT_EDUCATION_LEVELS = ["High School", "Bachelor", "Master", "PhD"]
PARENT_EDUCATION_WEIGHTS = [0.35, 0.40, 0.18, 0.07]          # realistic skew

PARTICIPATION_LEVELS = ["Low", "Medium", "High"]
# (participation is derived from other features, see below)


def _clamp(value: float, lo: float, hi: float) -> float:
    """Clamp a value between lo and hi."""
    return max(lo, min(hi, value))


def generate_student(student_id: int) -> dict:
    """Generate a single realistic student record."""

    # ── demographics ─────────────────────────────────────────
    gender = random.choice(["Male", "Female"])
    first = random.choice(MALE_NAMES if gender == "Male" else FEMALE_NAMES)
    last = random.choice(LAST_NAMES)
    name = f"{first} {last}"
    age = int(_clamp(np.random.normal(20, 1.5), 17, 25))

    parent_education = np.random.choice(
        PARENT_EDUCATION_LEVELS, p=PARENT_EDUCATION_WEIGHTS
    )

    # ── academic features (correlated) ───────────────────────
    # Base "ability" factor drives correlated scores
    ability = np.random.normal(0.60, 0.18)  # 0‑1 scale roughly

    attendance = _clamp(np.random.normal(ability * 95, 10), 30, 100)
    study_hours = _clamp(np.random.normal(ability * 30, 6), 0, 40)
    previous_marks = _clamp(np.random.normal(ability * 90, 12), 10, 100)
    assignment_score = _clamp(np.random.normal(ability * 88, 10), 0, 100)
    internal_test = _clamp(np.random.normal(ability * 85, 11), 0, 100)

    # ── behavioral features ──────────────────────────────────
    # Absence count inversely related to attendance
    absence_count = int(_clamp(
        np.random.normal((100 - attendance) * 0.35, 3), 0, 30
    ))

    # Participation depends on study hours + some randomness
    part_score = (study_hours / 40) * 0.6 + (attendance / 100) * 0.4
    part_score += np.random.normal(0, 0.1)
    if part_score >= 0.60:
        participation = "High"
    elif part_score >= 0.35:
        participation = "Medium"
    else:
        participation = "Low"

    # ── weighted performance score ───────────────────────────
    # Each feature is normalized to 0‑1 before weighting
    parent_edu_bonus = {
        "High School": 0.0, "Bachelor": 0.3, "Master": 0.6, "PhD": 0.9
    }[parent_education]
    participation_bonus = {"Low": 0.0, "Medium": 0.5, "High": 1.0}[participation]

    perf_score = (
        0.20 * (attendance / 100)
        + 0.20 * (study_hours / 40)
        + 0.20 * (previous_marks / 100)
        + 0.15 * (assignment_score / 100)
        + 0.10 * (internal_test / 100)
        + 0.05 * participation_bonus
        + 0.05 * parent_edu_bonus
        + 0.05 * (1 - absence_count / 30)
    )
    # Add small noise so the boundary is not perfectly deterministic
    perf_score += np.random.normal(0, 0.03)

    # ── label ────────────────────────────────────────────────
    if perf_score >= 0.65:
        performance = "High"
    elif perf_score >= 0.42:
        performance = "Medium"
    else:
        performance = "Low"

    return {
        "student_id": student_id,
        "name": name,
        "age": age,
        "gender": gender,
        "attendance": round(attendance, 1),
        "study_hours": round(study_hours, 1),
        "previous_marks": round(previous_marks, 1),
        "assignment_score": round(assignment_score, 1),
        "internal_test_score": round(internal_test, 1),
        "participation_level": participation,
        "parent_education": parent_education,
        "absence_count": absence_count,
        "performance": performance,
    }


def main():
    print("=" * 60)
    print("  Generating Synthetic Student Dataset")
    print("=" * 60)

    # ── generate records ─────────────────────────────────────
    records = [generate_student(i + 1) for i in range(NUM_STUDENTS)]
    df = pd.DataFrame(records)

    # ── introduce ~2 % missing values for realism ────────────
    missing_cols = [
        "attendance", "study_hours", "previous_marks",
        "assignment_score", "internal_test_score",
    ]
    for col in missing_cols:
        mask = np.random.random(NUM_STUDENTS) < 0.02
        df.loc[mask, col] = np.nan

    # ── save ─────────────────────────────────────────────────
    os.makedirs("data", exist_ok=True)
    output_path = os.path.join("data", "students.csv")
    df.to_csv(output_path, index=False)

    # ── summary ──────────────────────────────────────────────
    print(f"\n[OK] Dataset saved to: {output_path}")
    print(f"   Total records : {len(df)}")
    print(f"\n[DIST] Performance distribution:")
    print(df["performance"].value_counts().to_string())
    print(f"\n[INFO] Feature summary:")
    print(df.describe().round(2).to_string())
    print(f"\n[CHECK] Missing values:")
    missing = df.isnull().sum()
    print(missing[missing > 0].to_string() if missing.any() else "   None")
    print(f"\n[SAMPLE] Sample records (first 5):")
    print(df.head().to_string(index=False))
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
