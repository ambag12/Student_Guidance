"""
ReviewAgent — Validates whether the recommended stream is supported by the marks.
Uses Grok.ai for intelligent review. Saves the final result via storage utility.
"""

from utils.llm_client import get_llm_response
from utils.storage import save_response


def run(
    student_raw: dict,
    student_structured: dict,
    recommendation: dict,
    analysis_result: dict,
) -> dict:
    """
    ReviewAgent entry point.

    Args:
        student_raw: Original student record from JSONL.
        student_structured: Structured grade data.
        recommendation: Output from RecommendationAgent.
        analysis_result: Output from MarksAnalysisAgent.

    Returns:
        Dict with review_verdict, review_notes, and saved_file path.
    """
    subject_averages = analysis_result["subject_averages"]
    cluster_scores = analysis_result["cluster_scores"]
    recommended_stream = recommendation["recommended_stream"]
    interest_meter = recommendation["interest_meter"]

    # Build review prompt for Grok
    prompt = f"""You are a senior academic review officer. A recommendation has been made for a student. Your job is to VALIDATE whether the student's marks actually SUPPORT this recommendation.

Student: {student_structured['name']} ({student_structured['student_id']})

Raw Marks:
  Class 8: {student_structured['class_8']}
  Class 9: {student_structured['class_9']}
  Class 10: {student_structured['class_10']}

Subject Averages:
{_format_averages(subject_averages)}

Cluster Scores:
  - Biology: {cluster_scores['Biology']['score']}
  - Science (PCM): {cluster_scores['Science (PCM)']['score']}
  - Commerce: {cluster_scores['Commerce']['score']} (eligible: {cluster_scores['Commerce'].get('eligible', True)})

RECOMMENDATION: {recommended_stream}
Interest Meter: {interest_meter}/100

Your task:
1. State whether the marks SUPPORT or CONTRADICT the recommendation.
2. Give 2-4 specific reasons referencing actual subject averages.
3. Flag any mismatches (e.g., low marks in key subjects for the recommended stream).

Format your response as:
VERDICT: SUPPORTED or CONTRADICTED
NOTES:
- [reason 1]
- [reason 2]
- [reason 3]
"""

    system_prompt = (
        "You are a strict academic reviewer. Be objective and data-driven. "
        "Only output in the exact format requested."
    )

    review_text = get_llm_response(prompt, system_prompt)

    # Parse verdict from response
    verdict = "SUPPORTED"
    if "CONTRADICTED" in review_text.upper():
        verdict = "CONTRADICTED"

    # Extract notes (everything after NOTES:)
    notes = review_text
    if "NOTES:" in review_text:
        notes = review_text.split("NOTES:", 1)[1].strip()

    # Build the full response data
    response_data = {
        "recommended_stream": recommended_stream,
        "interest_meter": interest_meter,
        "justification": recommendation["justification"],
        "review_verdict": verdict,
        "review_notes": notes,
    }

    # Save to prev_resp/
    saved_path = save_response(student_raw, response_data)

    return {
        "review_verdict": verdict,
        "review_notes": notes,
        "saved_file": saved_path,
    }


def _format_averages(averages: dict) -> str:
    """Format subject averages as a readable list."""
    lines = []
    for subj, avg in sorted(averages.items()):
        lines.append(f"  - {subj}: {avg}")
    return "\n".join(lines)
