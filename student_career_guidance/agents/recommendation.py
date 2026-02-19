"""
RecommendationAgent — Picks the best stream and computes the Interest Meter.
Uses Grok.ai for intelligent reasoning on top of cluster scores.
"""

from utils.llm_client import get_llm_response


def _compute_interest_meter(cluster_scores: dict) -> tuple:
    """
    Compute the Interest Meter (0–100) based on the SDD formula.

    Returns:
        (recommended_stream, interest_meter_score)
    """
    # Get scores for eligible clusters
    scores = {}
    for stream, data in cluster_scores.items():
        if stream == "Commerce" and not data.get("eligible", True):
            continue
        scores[stream] = data["score"]

    if not scores:
        return "Inconclusive", 0

    # Sort by score descending
    sorted_streams = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    top_stream, top_score = sorted_streams[0]
    second_best_score = sorted_streams[1][1] if len(sorted_streams) > 1 else 0

    # Interest Meter formula from SDD Section 10
    gap = top_score - second_best_score
    confidence_boost = min(gap * 0.5, 15)  # max 15 point boost
    interest_meter = int((top_score / 100) * 85 + confidence_boost)
    interest_meter = min(interest_meter, 100)

    return top_stream, interest_meter


def run(analysis_result: dict, student_structured: dict) -> dict:
    """
    RecommendationAgent entry point.

    Args:
        analysis_result: Output from MarksAnalysisAgent.
        student_structured: Structured student data for context.

    Returns:
        Dict with recommended_stream, interest_meter, justification.
    """
    cluster_scores = analysis_result["cluster_scores"]
    subject_averages = analysis_result["subject_averages"]

    recommended_stream, interest_meter = _compute_interest_meter(cluster_scores)

    # Build a prompt for Grok to generate a human-readable justification
    prompt = f"""You are a student career guidance counselor. Based on the following analysis of a student's marks across Class 8, 9, and 10, provide a concise justification for recommending the "{recommended_stream}" stream.

Student: {student_structured['name']} ({student_structured['student_id']})

Subject Averages (across Class 8–10):
{_format_averages(subject_averages)}

Stream Cluster Scores:
- Biology: {cluster_scores['Biology']['score']} (subjects: {cluster_scores['Biology']['subjects']})
- Science (PCM): {cluster_scores['Science (PCM)']['score']} (subjects: {cluster_scores['Science (PCM)']['subjects']})
- Commerce: {cluster_scores['Commerce']['score']} (eligible: {cluster_scores['Commerce'].get('eligible', True)}, subjects: {cluster_scores['Commerce']['subjects']})

Recommended Stream: {recommended_stream}
Interest Meter: {interest_meter}/100

Provide a brief justification in 3-5 bullet points explaining WHY this stream is the best fit. Focus on specific subject strengths and trends. Format each bullet starting with "- ".
"""

    system_prompt = (
        "You are an expert academic counselor. Be concise, data-driven, and specific. "
        "Only output the bullet points, no preamble."
    )

    justification = get_llm_response(prompt, system_prompt)

    return {
        "recommended_stream": recommended_stream,
        "interest_meter": interest_meter,
        "justification": justification,
        "cluster_scores": {
            stream: data["score"] for stream, data in cluster_scores.items()
        },
    }


def _format_averages(averages: dict) -> str:
    """Format subject averages as a readable list."""
    lines = []
    for subj, avg in sorted(averages.items()):
        lines.append(f"  - {subj}: {avg}")
    return "\n".join(lines)
