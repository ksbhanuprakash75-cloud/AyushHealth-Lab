"""Import exactly 1,000 Kaggle synthetic healthcare records into a new SQLite DB."""
import csv
import random
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
csv_path = ROOT / "healthcare_dataset.csv"
db = ROOT / "hospital.db"
if db.exists():
    raise SystemExit("hospital.db already exists; keeping your existing database.")
columns = ("Name", "Age", "Gender", "Blood Type", "Medical Condition", "Hospital")
with csv_path.open(encoding="utf-8-sig", newline="") as source:
    reader = csv.DictReader(source)
    if not (set(columns) | {"Admission Type", "Test Results"}).issubset(reader.fieldnames or []):
        raise SystemExit("CSV is missing required healthcare columns, including Admission Type and Test Results.")
    records = [row for row in reader if all(row[c].strip() for c in columns) and row["Age"].strip().isdigit()]
if len(records) < 1000:
    raise SystemExit("Need at least 1,000 valid records.")
patients = random.Random(42).sample(records, 1000)
with sqlite3.connect(db) as conn:
    conn.execute("""CREATE TABLE patients (
        patient_id INTEGER PRIMARY KEY, name TEXT, age INTEGER,
        gender TEXT, blood_group TEXT, diagnosis TEXT, hospital TEXT,
        admission_type TEXT NOT NULL, test_results TEXT NOT NULL)""")
    conn.executemany("INSERT INTO patients VALUES (?,?,?,?,?,?,?,?,?)", [
        (i, row["Name"], int(row["Age"]), row["Gender"], row["Blood Type"],
         row["Medical Condition"], row["Hospital"],
         (row.get("Admission Type") or "").strip().title() or "Unknown",
         (row.get("Test Results") or "").strip().title() or "Unknown") for i, row in enumerate(patients,1)])
    print("Total patients:", conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0])
