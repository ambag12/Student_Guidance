"""
Response storage utility — saves guidance results to /prev_resp/.
"""

import json
import os
from datetime import datetime


PREV_RESP_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "prev_resp")


def save_response(student_data: dict, response_data: dict) -> str:
    """
    Save a guidance response to the prev_resp/ directory.

    Args:
        student_data: The original student record (request).
        response_data: The guidance result (recommended stream, interest meter, etc.).

    Returns:
        The file path of the saved response.
    """
    os.makedirs(PREV_RESP_DIR, exist_ok=True)

    student_id = student_data.get("student_id", "UNKNOWN")
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{student_id}_{timestamp_str}.json"
    filepath = os.path.join(PREV_RESP_DIR, filename)

    payload = {
        "request": {
            "student_id": student_data.get("student_id"),
            "name": student_data.get("name"),
            "grades": student_data.get("grades"),
        },
        "response": response_data,
        "timestamp": datetime.now().isoformat() + "Z",
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    return filepath
