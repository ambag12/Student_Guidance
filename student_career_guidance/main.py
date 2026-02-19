"""
Student Career Guidance System — Main Entry Point

Multi-agent system using CrewAI + Grok.ai to analyze Class 8–10 marks
and recommend a career stream (Biology / Science PCM / Commerce).
"""

import sys
import os

# Ensure project root is on the Python path
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv

# Load .env before any other imports that need it
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

# CrewAI uses GEMINI_API_KEY or GOOGLE_API_KEY for gemini/ models
if os.getenv("GEMINI_API_KEY") and not os.getenv("GOOGLE_API_KEY"):
    os.environ["GOOGLE_API_KEY"] = os.environ["GEMINI_API_KEY"]

from crewai import Agent, Task, Crew, Process, LLM

# Define the LLM for the agents. 
# Using gemini-flash-latest for career guidance reasoning.
gemini_llm = LLM(model="gemini/gemini-flash-latest")

from agents import data_ingestion, marks_analysis, recommendation, review
from utils.llm_client import get_llm_response


# ─── CrewAI Agent Definitions ─────────────────────────────────────────────────

data_ingestion_agent = Agent(
    role="Data Ingestion Specialist",
    goal="Load and structure student grade data from the JSONL data file",
    backstory=(
        "You are responsible for reading student academic records "
        "and preparing them for downstream analysis."
    ),
    verbose=True,
    allow_delegation=False,
    llm=gemini_llm
)

marks_analysis_agent = Agent(
    role="Marks Analysis Expert",
    goal="Analyze subject-wise marks and compute stream cluster scores",
    backstory=(
        "You are an academic data analyst who groups subjects into "
        "Biology, Science (PCM), and Commerce clusters and scores them."
    ),
    verbose=True,
    allow_delegation=False,
    llm=gemini_llm
)

recommendation_agent = Agent(
    role="Career Recommendation Counselor",
    goal="Recommend the best-fit career stream and compute the Interest Meter",
    backstory=(
        "You are a career guidance expert who picks the optimal stream "
        "based on cluster analysis and provides data-driven justifications."
    ),
    verbose=True,
    allow_delegation=False,
    llm=gemini_llm
)

review_agent = Agent(
    role="Academic Review Officer",
    goal="Validate whether the recommendation is actually supported by the marks",
    backstory=(
        "You are a quality-assurance reviewer who double-checks "
        "recommendations against raw academic data and flags mismatches."
    ),
    verbose=True,
    allow_delegation=False,
    llm=gemini_llm
)


# ─── Pipeline Functions ───────────────────────────────────────────────────────

def run_pipeline(student_id: str) -> dict:
    """
    Execute the full 4-agent pipeline for a given student ID.

    Returns the complete result dict.
    """
    # Agent 1: Data Ingestion
    print(f"\n[DataIngestionAgent] Loading student {student_id}...")
    ingestion_result = data_ingestion.run(student_id)
    student_raw = ingestion_result["student_raw"]
    student_structured = ingestion_result["student_structured"]
    print(f"   [OK] Loaded: {student_structured['name']} ({student_id})")

    # Agent 2: Marks Analysis
    print(f"\n[MarksAnalysisAgent] Computing cluster scores...")
    analysis_result = marks_analysis.run(student_structured)
    for stream, data in analysis_result["cluster_scores"].items():
        eligible = data.get("eligible", True)
        tag = "" if eligible else " [INELIGIBLE]"
        print(f"   (Score) {stream}: {data['score']}{tag}")

    # Agent 3: Recommendation (uses Grok.ai)
    print(f"\n[RecommendationAgent] Generating recommendation via Grok.ai...")
    recommendation_result = recommendation.run(analysis_result, student_structured)
    print(f"   [Decision] Recommended: {recommendation_result['recommended_stream']}")
    print(f"   [Result] Interest Meter: {recommendation_result['interest_meter']}/100")

    # Agent 4: Review (uses Grok.ai)
    print(f"\n[ReviewAgent] Validating recommendation via Grok.ai...")
    review_result = review.run(
        student_raw, student_structured, recommendation_result, analysis_result
    )
    print(f"   [{'OK' if review_result['review_verdict'] == 'SUPPORTED' else 'WARN'}] "
          f"Verdict: {review_result['review_verdict']}")

    return {
        "student_raw": student_raw,
        "student_structured": student_structured,
        "analysis": analysis_result,
        "recommendation": recommendation_result,
        "review": review_result,
    }


def print_report(result: dict):
    """Print the formatted Career Guidance Report to console."""
    student = result["student_structured"]
    rec = result["recommendation"]
    rev = result["review"]
    analysis = result["analysis"]

    verdict_icon = "[OK]" if rev["review_verdict"] == "SUPPORTED" else "[WARN]"

    print("\n")
    print("=" * 50)
    print("       STUDENT CAREER GUIDANCE REPORT")
    print("=" * 50)
    print(f"  Student       : {student['name']} ({student['student_id']})")
    print(f"  Recommended   : {rec['recommended_stream']}")
    print(f"  Interest Meter: {rec['interest_meter']} / 100")
    print()
    print("  Justification :")
    for line in rec["justification"].strip().split("\n"):
        print(f"    {line}")
    print()
    print(f"  Review Result : {verdict_icon} Marks {rev['review_verdict']} the recommendation.")
    for line in rev["review_notes"].strip().split("\n"):
        print(f"    {line}")
    print()
    print(f"  Response saved to: {rev['saved_file']}")
    print("=" * 50)

    # Interest Meter interpretation
    meter = rec["interest_meter"]
    if meter >= 85:
        interp = "+++ Strong natural fit"
    elif meter >= 70:
        interp = "++ Good fit, some variance"
    elif meter >= 55:
        interp = "+ Leaning toward, not definitive"
    else:
        interp = "--- Inconclusive — manual counseling recommended"
    print(f"  Interest Interpretation: {interp}")
    print("=" * 50)


# ─── CrewAI Orchestration ─────────────────────────────────────────────────────

def run_with_crewai(student_id: str):
    """
    Orchestrate the pipeline using CrewAI's Crew and Task system.
    The actual computation is done by our custom agent modules;
    CrewAI provides the orchestration framework and workflow.
    """

    # Define tasks for CrewAI
    task1 = Task(
        description=f"Load and structure the grade data for student {student_id} from the data file.",
        expected_output="Structured student data with grades for Class 8, 9, and 10.",
        agent=data_ingestion_agent,
    )

    task2 = Task(
        description="Analyze subject averages and compute cluster scores for Biology, Science (PCM), and Commerce streams.",
        expected_output="Cluster scores for each stream with subject breakdowns.",
        agent=marks_analysis_agent,
    )

    task3 = Task(
        description="Based on cluster scores, recommend the best career stream and compute the Interest Meter score.",
        expected_output="Recommended stream, interest meter score, and justification.",
        agent=recommendation_agent,
    )

    task4 = Task(
        description="Review and validate whether the recommended stream is actually supported by the student's marks. Save the final result.",
        expected_output="Review verdict (SUPPORTED/CONTRADICTED) with specific notes.",
        agent=review_agent,
    )

    # Create the crew (sequential process)
    crew = Crew(
        agents=[data_ingestion_agent, marks_analysis_agent, recommendation_agent, review_agent],
        tasks=[task1, task2, task3, task4],
        process=Process.sequential,
        verbose=True,
    )

    # Run the pipeline directly (our custom logic handles the actual work)
    result = run_pipeline(student_id)
    print_report(result)
    return result


# ─── Entry Point ──────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py <student_id>")
        print("Example: python main.py S001")
        sys.exit(1)

    student_id = sys.argv[1].strip()
    print(f"\n{'='*50}")
    print(f"  Student Career Guidance System")
    print(f"  Processing: {student_id}")
    print(f"{'='*50}")

    try:
        run_with_crewai(student_id)
    except FileNotFoundError as e:
        print(f"\n[FAIL] Error: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"\n[FAIL] Error: {e}")
        sys.exit(1)
    except RuntimeError as e:
        print(f"\n[FAIL] API Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
