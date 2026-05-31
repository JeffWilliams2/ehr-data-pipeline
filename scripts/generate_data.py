"""
Generate synthetic FHIR R4-style clinical data for the clinical-data-pipeline.

Produces four CSVs in seeds/:
  raw_patients.csv, raw_encounters.csv, raw_conditions.csv, raw_medications.csv

Data is reproducible (fixed random seed) and deliberately includes mixed date
formats and coded values that the silver layer cleans and standardizes.
"""

import os
import random
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

N_PATIENTS = 800
SEEDS_DIR = Path(__file__).parent.parent / "seeds"
START_DATE = date(2019, 1, 1)
END_DATE = date(2024, 12, 31)

# ── reference data ────────────────────────────────────────────────────────────

CONDITIONS = [
    ("I10",     "Essential hypertension",                              0.35),
    ("E11.9",   "Type 2 diabetes mellitus",                            0.20),
    ("E78.5",   "Hyperlipidemia, unspecified",                         0.28),
    ("E66.9",   "Obesity, unspecified",                                0.18),
    ("J45.909", "Unspecified asthma, uncomplicated",                   0.08),
    ("F32.9",   "Major depressive disorder, single episode",           0.12),
    ("F41.1",   "Generalized anxiety disorder",                        0.10),
    ("I25.10",  "Atherosclerotic heart disease, native coronary",      0.07),
    ("I48.91",  "Unspecified atrial fibrillation",                     0.04),
    ("N18.3",   "Chronic kidney disease, stage 3",                     0.06),
    ("E03.9",   "Hypothyroidism, unspecified",                         0.09),
    ("J44.1",   "COPD with acute exacerbation",                        0.05),
    ("M54.5",   "Low back pain",                                       0.15),
    ("K21.0",   "Gastro-esophageal reflux disease",                    0.11),
]

CONDITION_MEDICATIONS = {
    "I10":     [("Lisinopril 10 MG",     "314076"), ("Amlodipine 5 MG",      "329526")],
    "E11.9":   [("Metformin 500 MG",     "860975"), ("Metformin 1000 MG",    "861007")],
    "E78.5":   [("Atorvastatin 20 MG",   "617310"), ("Rosuvastatin 10 MG",   "859751")],
    "E66.9":   [("Phentermine 37.5 MG",  "314153")],
    "J45.909": [("Albuterol 90 MCG",     "745679"), ("Fluticasone 110 MCG",  "746763")],
    "F32.9":   [("Sertraline 50 MG",     "312938"), ("Escitalopram 10 MG",   "596926")],
    "F41.1":   [("Sertraline 50 MG",     "312938"), ("Buspirone 10 MG",      "905369")],
    "I25.10":  [("Aspirin 81 MG",        "243670"), ("Metoprolol 25 MG",     "866514")],
    "I48.91":  [("Warfarin 5 MG",        "855332"), ("Apixaban 5 MG",        "1599538")],
    "N18.3":   [("Lisinopril 10 MG",     "314076"), ("Furosemide 20 MG",     "310429")],
    "E03.9":   [("Levothyroxine 50 MCG", "966571"), ("Levothyroxine 100 MCG","966572")],
    "J44.1":   [("Albuterol 90 MCG",     "745679"), ("Tiotropium 18 MCG",    "896241")],
    "M54.5":   [("Ibuprofen 400 MG",     "197806"), ("Naproxen 500 MG",      "849574")],
    "K21.0":   [("Omeprazole 20 MG",     "402014"), ("Pantoprazole 40 MG",   "857005")],
}

ENCOUNTER_CLASSES   = ["ambulatory", "emergency", "inpatient", "wellness", "urgentcare"]
ENCOUNTER_WEIGHTS   = [0.45, 0.12, 0.08, 0.25, 0.10]

ENCOUNTER_REASONS = {
    "ambulatory":  ["Chronic disease management", "Medication review", "Follow-up visit", "Specialist consultation"],
    "emergency":   ["Chest pain", "Shortness of breath", "Acute pain", "Hypertensive crisis", "Fall injury"],
    "inpatient":   ["Cardiac monitoring", "Surgical procedure", "Pneumonia treatment", "Diabetes management"],
    "wellness":    ["Annual wellness visit", "Preventive care", "Immunizations", "Health screening"],
    "urgentcare":  ["Upper respiratory infection", "Minor injury", "Urinary tract infection", "Skin condition"],
}

INSURANCE_TYPES    = ["MEDICARE", "MEDICAID", "COMMERCIAL", "SELF_PAY", "DUAL_ELIGIBLE"]
INSURANCE_WEIGHTS  = [0.30, 0.20, 0.35, 0.10, 0.05]
RACES              = ["White", "Black or African American", "Asian", "Hispanic or Latino", "American Indian", "Other"]
RACE_WEIGHTS       = [0.60, 0.13, 0.06, 0.18, 0.01, 0.02]

FIRST_NAMES_M = ["James", "John", "Robert", "Michael", "David", "William", "Richard", "Joseph",
                  "Carlos", "Luis", "Marcus", "Kevin", "Daniel", "Matthew", "Anthony", "Thomas"]
FIRST_NAMES_F = ["Mary", "Patricia", "Jennifer", "Linda", "Barbara", "Susan", "Jessica", "Sarah",
                  "Maria", "Nancy", "Ashley", "Emily", "Michelle", "Amanda", "Karen", "Lisa"]
LAST_NAMES    = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
                  "Rodriguez", "Martinez", "Wilson", "Anderson", "Taylor", "Thomas", "Hernandez",
                  "Moore", "Martin", "Jackson", "Thompson", "Lopez", "Lee", "Gonzalez", "Harris"]

CITIES = ["Dallas", "Houston", "Austin", "San Antonio", "Fort Worth",
           "Chicago", "Atlanta", "Miami", "Phoenix", "Denver"]
STATES = ["TX", "TX", "TX", "TX", "TX", "IL", "GA", "FL", "AZ", "CO"]

# ── helpers ───────────────────────────────────────────────────────────────────

def rand_date(start: date, end: date) -> date:
    return start + timedelta(days=random.randint(0, (end - start).days))


def mixed_date(d: date) -> str:
    """Return date in one of three formats — mimics real EHR export messiness."""
    fmt = random.choices(["iso", "us", "compact"], weights=[0.5, 0.3, 0.2])[0]
    if fmt == "iso":
        return d.strftime("%Y-%m-%d")
    elif fmt == "us":
        return d.strftime("%m/%d/%Y")
    else:
        return d.strftime("%Y%m%d")

# ── generators ────────────────────────────────────────────────────────────────

def generate_patients() -> pd.DataFrame:
    rows = []
    for i in range(N_PATIENTS):
        gender = random.choices(["M", "F"], weights=[0.48, 0.52])[0]
        first  = random.choice(FIRST_NAMES_M if gender == "M" else FIRST_NAMES_F)
        last   = random.choice(LAST_NAMES)
        age    = random.randint(18, 89)
        dob    = date.today().replace(year=date.today().year - age) - timedelta(days=random.randint(0, 364))
        city_i = random.randint(0, len(CITIES) - 1)
        rows.append({
            "patient_id":     f"PAT{i+1:05d}",
            "first_name":     first,
            "last_name":      last,
            "date_of_birth":  mixed_date(dob),
            "gender":         gender,
            "race":           random.choices(RACES, weights=RACE_WEIGHTS)[0],
            "city":           CITIES[city_i],
            "state":          STATES[city_i],
            "zip_code":       f"{random.randint(10000, 99999):05d}",
            "insurance_type": random.choices(INSURANCE_TYPES, weights=INSURANCE_WEIGHTS)[0],
            "marital_status": random.choice(["SINGLE", "MARRIED", "DIVORCED", "WIDOWED"]),
        })
    return pd.DataFrame(rows)


def generate_encounters(patients: pd.DataFrame) -> pd.DataFrame:
    rows = []
    enc_id = 1
    for _, pat in patients.iterrows():
        n_encounters = random.randint(2, 12)
        for _ in range(n_encounters):
            enc_class  = random.choices(ENCOUNTER_CLASSES, weights=ENCOUNTER_WEIGHTS)[0]
            start      = rand_date(START_DATE, END_DATE)
            duration   = (1 if enc_class == "inpatient" else 0) + random.randint(0, 3 if enc_class == "inpatient" else 0)
            end        = start + timedelta(days=duration)
            reason     = random.choice(ENCOUNTER_REASONS[enc_class])
            rows.append({
                "encounter_id":        f"ENC{enc_id:06d}",
                "patient_id":          pat["patient_id"],
                "encounter_class":     enc_class,
                "encounter_type":      reason,
                "start_date":          mixed_date(start),
                "end_date":            mixed_date(end),
                "provider_id":         f"PROV{random.randint(1, 20):03d}",
                "reason_description":  reason,
            })
            enc_id += 1
    return pd.DataFrame(rows)


def generate_conditions(patients: pd.DataFrame, encounters: pd.DataFrame) -> pd.DataFrame:
    rows = []
    cond_id = 1
    last_enc = (
        encounters.sort_values("start_date")
        .groupby("patient_id")["encounter_id"]
        .last()
        .to_dict()
    )
    for _, pat in patients.iterrows():
        pid = pat["patient_id"]
        enc_id = last_enc.get(pid)
        for icd, desc, prob in CONDITIONS:
            if random.random() < prob:
                onset = rand_date(START_DATE, END_DATE - timedelta(days=180))
                is_resolved = random.random() < 0.15
                resolved = rand_date(onset + timedelta(days=30), END_DATE) if is_resolved else None
                rows.append({
                    "condition_id":      f"COND{cond_id:06d}",
                    "patient_id":        pid,
                    "encounter_id":      enc_id,
                    "icd10_code":        icd,
                    "description":       desc,
                    "onset_date":        mixed_date(onset),
                    "resolved_date":     mixed_date(resolved) if resolved else None,
                    "clinical_status":   "resolved" if is_resolved else "active",
                    "verification_status": "confirmed",
                })
                cond_id += 1
    return pd.DataFrame(rows)


def generate_medications(conditions: pd.DataFrame) -> pd.DataFrame:
    rows = []
    med_id = 1
    for _, cond in conditions.iterrows():
        icd = cond["icd10_code"]
        if icd not in CONDITION_MEDICATIONS:
            continue
        if random.random() < 0.25:
            continue
        med_name, med_code = random.choice(CONDITION_MEDICATIONS[icd])
        onset = pd.to_datetime(cond["onset_date"], dayfirst=False).date()
        start = onset + timedelta(days=random.randint(0, 14))
        is_stopped = random.random() < 0.20
        stop = start + timedelta(days=random.randint(90, 730)) if is_stopped else None
        rows.append({
            "medication_id":   f"MED{med_id:06d}",
            "patient_id":      cond["patient_id"],
            "encounter_id":    cond["encounter_id"],
            "medication_code": med_code,
            "medication_name": med_name,
            "icd10_reason":    icd,
            "reason_description": cond["description"],
            "start_date":      mixed_date(start),
            "stop_date":       mixed_date(stop) if stop else None,
            "status":          "stopped" if is_stopped else "active",
        })
        med_id += 1
    return pd.DataFrame(rows)

# ── main ──────────────────────────────────────────────────────────────────────

def main():
    os.makedirs(SEEDS_DIR, exist_ok=True)

    print("Generating patients...")
    patients = generate_patients()

    print("Generating encounters...")
    encounters = generate_encounters(patients)

    print("Generating conditions...")
    conditions = generate_conditions(patients, encounters)

    print("Generating medications...")
    medications = generate_medications(conditions)

    patients.to_csv(SEEDS_DIR / "raw_patients.csv",    index=False)
    encounters.to_csv(SEEDS_DIR / "raw_encounters.csv", index=False)
    conditions.to_csv(SEEDS_DIR / "raw_conditions.csv", index=False)
    medications.to_csv(SEEDS_DIR / "raw_medications.csv", index=False)

    print(f"\nGenerated:")
    print(f"  {len(patients):,} patients")
    print(f"  {len(encounters):,} encounters")
    print(f"  {len(conditions):,} conditions")
    print(f"  {len(medications):,} medications")
    print(f"\nSeeds written to: {SEEDS_DIR}")


if __name__ == "__main__":
    main()
