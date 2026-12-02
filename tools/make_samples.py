"""Generate the synthetic sample datasets and the skill's self-test file.

Run from the repo root:  python tools/make_samples.py
Needs pyreadstat (development only).
"""

import os

import numpy as np
import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "samples")
ASSETS = os.path.join(ROOT, "frimdata", "assets")

LIKERT = {1: "Strongly disagree", 2: "Disagree", 3: "Neutral", 4: "Agree", 5: "Strongly agree"}


def exam_anxiety(n=200, seed=42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    gender = rng.choice([1, 2], size=n)
    anxiety_latent = rng.normal(0, 1, n) + 0.4 * (gender == 2)
    items = {}
    for i in range(1, 6):
        raw = np.round(3 + 0.9 * anxiety_latent + rng.normal(0, 0.8, n))
        items[f"anx{i}"] = np.clip(raw, 1, 5).astype(float)
    df = pd.DataFrame({"id": np.arange(1, n + 1, dtype=float), "gender": gender.astype(float)})
    df["age"] = np.round(rng.normal(21, 2.5, n)).clip(17, 35)
    df.loc[rng.choice(n, 6, replace=False), "age"] = 99  # missing-value code
    df["group"] = rng.choice(["Lecture", "Online", "Hybrid"], size=n)
    for k, v in items.items():
        df[k] = v
    df["study_hours"] = np.round(np.clip(rng.normal(12, 4, n) - 1.5 * anxiety_latent, 0, None), 1)
    df["exam_score"] = np.round(np.clip(55 + 1.6 * df["study_hours"] - 5 * anxiety_latent
                                        + rng.normal(0, 8, n), 0, 100), 1)
    df["passed"] = (df["exam_score"] >= 60).astype(float)
    df["test_date"] = pd.Timestamp("2026-05-04") + pd.to_timedelta(rng.integers(0, 30, n), unit="D")
    # A few genuinely missing answers.
    df.loc[rng.choice(n, 5, replace=False), "anx3"] = np.nan
    return df


def write_sav(df: pd.DataFrame, path: str, **kw) -> None:
    pyreadstat.write_sav(
        df, path,
        file_label="Frimdata sample: exam anxiety (synthetic)",
        column_labels={
            "id": "Participant ID", "gender": "Gender", "age": "Age in years",
            "group": "Teaching format", "anx1": "I worry before exams",
            "anx2": "My mind goes blank in exams", "anx3": "I feel nervous during exams",
            "anx4": "I lose sleep before exams", "anx5": "I panic when I see hard questions",
            "study_hours": "Study hours per week", "exam_score": "Exam score (0-100)",
            "passed": "Passed the exam", "test_date": "Date of exam",
        },
        variable_value_labels={
            "gender": {1: "Male", 2: "Female"},
            "passed": {0: "No", 1: "Yes"},
            **{f"anx{i}": LIKERT for i in range(1, 6)},
        },
        missing_ranges={"age": [99]},
        variable_measure={
            "id": "nominal", "gender": "nominal", "age": "scale", "group": "nominal",
            **{f"anx{i}": "ordinal" for i in range(1, 6)},
            "study_hours": "scale", "exam_score": "scale", "passed": "nominal", "test_date": "scale",
        },
        **kw,
    )


def write_messy(df: pd.DataFrame) -> None:
    """Files with common data problems, to test Frimdata's warnings."""
    rng = np.random.default_rng(7)
    m = df[["id", "gender", "age", "exam_score"]].head(60).copy()
    m["satisfaction"] = rng.integers(1, 6, len(m)).astype(float)
    m.loc[[3, 17, 42], "satisfaction"] = -9          # missing code
    m["income"] = [f"{x:.0f}" for x in rng.normal(2500, 600, len(m))]
    m.loc[[5, 20], "income"] = "unknown"              # numbers stored as text
    m["notes"] = np.nan                               # empty column
    m["country"] = "NL"                               # same value everywhere
    m["survey_date"] = [f"{d}/{mo}/2026" for d, mo in zip(rng.integers(1, 28, len(m)),
                                                          rng.integers(1, 13, len(m)))]  # day/month unclear
    m.loc[[8, 9], "exam_score"] = np.nan              # blank cells
    csv_path = os.path.join(SAMPLES, "messy_survey.csv")
    m.to_csv(csv_path, index=False)
    # Duplicate column name.
    with open(csv_path, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    lines[0] = lines[0].replace("country", "age")
    with open(csv_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    # Workbook with several sheets.
    with pd.ExcelWriter(os.path.join(SAMPLES, "multi_sheet.xlsx")) as xw:
        df.head(100).to_excel(xw, sheet_name="wave1", index=False)
        df.tail(100).to_excel(xw, sheet_name="wave2", index=False)
        pd.DataFrame({"note": ["Made-up data for testing Frimdata"]}).to_excel(xw, sheet_name="readme", index=False)


def main() -> None:
    os.makedirs(SAMPLES, exist_ok=True)
    os.makedirs(ASSETS, exist_ok=True)
    df = exam_anxiety()

    write_sav(df, os.path.join(SAMPLES, "exam_anxiety.sav"), row_compress=True)
    df.to_csv(os.path.join(SAMPLES, "exam_anxiety.csv"), index=False)
    df.to_excel(os.path.join(SAMPLES, "exam_anxiety.xlsx"), index=False, sheet_name="data")
    # European-style CSV: semicolon separator, decimal comma.
    df.to_csv(os.path.join(SAMPLES, "exam_anxiety_eu.csv"), index=False, sep=";", decimal=",")

    write_messy(df)

    small = df.head(5).copy()
    write_sav(small, os.path.join(ASSETS, "selftest.sav"), row_compress=True)
    print("Samples written to", SAMPLES)


if __name__ == "__main__":
    main()
