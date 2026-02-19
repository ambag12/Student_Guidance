"""
DataIngestionAgent — Reads student data from students.jsonl and structures it.
"""

import json
import os

DATA_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "students.jsonl")


def load_student(student_id: str) -> dict:
    """
    Load a single student record from students.jsonl by student_id.

    Args:
        student_id: The ID to search for (e.g. 'S001').

    Returns:
        The full student dict with keys: student_id, name, grades.

    Raises:
        ValueError: If the student ID is not found in the data file.
        FileNotFoundError: If students.jsonl does not exist.
    """
    if not os.path.exists(DATA_FILE):
        raise FileNotFoundError(f"Data file not found: {DATA_FILE}")

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            if record.get("student_id") == student_id:
                return record

    raise ValueError(f"Student with ID '{student_id}' not found in {DATA_FILE}")


def structure_grades(student: dict) -> dict:
    """
    Extract and structure grade data from a student record.

    Returns a dict:
    {
        "student_id": "S001",
        "name": "Ayesha Khan",
        "class_8": {"Math": 88, ...},
        "class_9": {"Math": 91, ...},
        "class_10": {"Math": 93, ...},
        "all_subjects": ["Math", "Science", "Physics", ...]
    }
    """
    grades = student.get("grades", {})
    all_subjects = set()
    for class_key in ["class_8", "class_9", "class_10"]:
        class_grades = grades.get(class_key, {})
        all_subjects.update(class_grades.keys())

    return {
        "student_id": student["student_id"],
        "name": student["name"],
        "class_8": grades.get("class_8", {}),
        "class_9": grades.get("class_9", {}),
        "class_10": grades.get("class_10", {}),
        "all_subjects": sorted(all_subjects),
    }


def run(student_id: str) -> dict:
    """
    DataIngestionAgent entry point.
    Loads a student by ID and returns structured grade data.
    """
    student = load_student(student_id)
    structured = structure_grades(student)
    return {"student_raw": student, "student_structured": structured}
