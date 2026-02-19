"""
MarksAnalysisAgent — Computes stream cluster scores from structured grade data.
"""


# Stream cluster definitions: subject name -> which clusters it belongs to
BIOLOGY_SUBJECTS = {"Biology", "Life_Science", "Environmental_Science", "Chemistry", "Science"}
PCM_SUBJECTS = {"Physics", "Math", "Chemistry", "Computer_Science", "Science"}
COMMERCE_SUBJECTS = {"Economics", "Business_Studies", "Accountancy", "Social_Studies", "Math"}


def _compute_subject_averages(structured: dict) -> dict:
    """
    Compute per-subject averages across Class 8, 9, 10.

    Returns:
        Dict mapping subject name -> average mark.
    """
    subject_totals = {}
    subject_counts = {}

    for class_key in ["class_8", "class_9", "class_10"]:
        class_grades = structured.get(class_key, {})
        for subject, mark in class_grades.items():
            subject_totals[subject] = subject_totals.get(subject, 0) + mark
            subject_counts[subject] = subject_counts.get(subject, 0) + 1

    return {
        subj: round(subject_totals[subj] / subject_counts[subj], 1)
        for subj in subject_totals
    }


def _compute_cluster_score(averages: dict, cluster_subjects: set) -> tuple:
    """
    Compute the weighted average score for a given cluster.

    Returns:
        (score, matched_subjects_dict) where matched_subjects_dict maps
        subject name -> average mark for subjects found in this cluster.
    """
    matched = {}
    for subj, avg in averages.items():
        if subj in cluster_subjects:
            matched[subj] = avg

    if not matched:
        return 0.0, {}

    score = round(sum(matched.values()) / len(matched), 1)
    return score, matched


def _check_commerce_eligibility(structured: dict) -> bool:
    """
    Commerce is INELIGIBLE if no commerce-specific subjects exist in any class.
    (Math alone doesn't count — need at least one of Economics, Accountancy, Business_Studies)
    """
    core_commerce = {"Economics", "Business_Studies", "Accountancy"}
    for class_key in ["class_8", "class_9", "class_10"]:
        class_grades = structured.get(class_key, {})
        if core_commerce.intersection(class_grades.keys()):
            return True
    return False


def run(structured: dict) -> dict:
    """
    MarksAnalysisAgent entry point.

    Args:
        structured: Output from DataIngestionAgent (the student_structured dict).

    Returns:
        Dict with subject_averages, cluster_scores, and eligibility info.
    """
    averages = _compute_subject_averages(structured)

    bio_score, bio_subjects = _compute_cluster_score(averages, BIOLOGY_SUBJECTS)
    pcm_score, pcm_subjects = _compute_cluster_score(averages, PCM_SUBJECTS)
    com_score, com_subjects = _compute_cluster_score(averages, COMMERCE_SUBJECTS)

    commerce_eligible = _check_commerce_eligibility(structured)
    if not commerce_eligible:
        com_score = 0.0

    cluster_scores = {
        "Biology": {"score": bio_score, "subjects": bio_subjects},
        "Science (PCM)": {"score": pcm_score, "subjects": pcm_subjects},
        "Commerce": {
            "score": com_score,
            "subjects": com_subjects,
            "eligible": commerce_eligible,
        },
    }

    return {
        "subject_averages": averages,
        "cluster_scores": cluster_scores,
        "commerce_eligible": commerce_eligible,
    }
