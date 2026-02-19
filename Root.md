# SDD — Student Career Guidance System

---

## 1. What We're Building

A multi-agent AI system that takes a student's subject-wise marks from **Class 8, 9, and 10**, analyzes the academic pattern, and recommends **one of three streams**:

- **Biology**
- **Science (PCM)**
- **Commerce**

The system also outputs an **Interest Meter (0–100)** that quantifies confidence in the recommendation.

---

## 2. Tech Stack

| Layer | Tool |
|---|---|
| Language | Python 3.10+ |
| LLM | Grok.ai (via API) |(create .env and reference Groak.ai key from their) |
| MCP | Tp Present the entire system workflow |
| Agent Framework | CrewAI (Multi-Agent) |
| RAG | ❌ None |
| Data Storage | Local `.jsonl` file (sample data) |
| Output | Console + saved response files |

---

## 3. Agents (CrewAI)

### Agent 1 — `DataIngestionAgent`
**Role:** Reads student data from `.jsonl` file and structures it for downstream agents.

**Responsibilities:**
- Load student record by ID from `students.jsonl`
- Extract subject marks per class (8, 9, 10)
- Pass structured data to the Analysis Agent

---

### Agent 2 — `MarksAnalysisAgent`
**Role:** Analyzes subject-wise marks across 3 classes to identify academic strengths.

**Responsibilities:**
- Compute per-subject averages across Class 8, 9, 10
- Group subjects into stream-relevant clusters:
  - **Biology cluster:** Biology, Life Science, Environmental Science, Chemistry
  - **Science (PCM) cluster:** Physics, Math, Chemistry, Computer Science
  - **Commerce cluster:** Economics, Business Studies, Accountancy, Social Studies, Math
- Score each cluster based on weighted averages
- Output cluster scores to the Recommendation Agent

---

### Agent 3 — `RecommendationAgent`
**Role:** Makes the final stream recommendation and computes the Interest Meter.

**Responsibilities:**
- Pick the highest-scoring stream cluster
- Compute **Interest Meter (0–100)** using:
  ```
  interest_meter = (top_cluster_score / max_possible_score) * 100
  ```
  Adjusted by margin over second-best cluster (confidence gap).
- Output: stream name + interest meter score + justification

---

### Agent 4 — `ReviewAgent`
**Role:** Validates whether the recommended stream is actually supported by the marks sent in the request.

**Responsibilities:**
- Re-examine the raw subject marks passed in the request
- Confirm or challenge the recommendation made by `RecommendationAgent`
- Flag mismatches (e.g., low Biology marks but Biology recommended)
- After review: save request params + response to `/prev_resp/` subfolder

---

## 4. Data Format

### File: `students.jsonl`

Each line = one student record.

```jsonl
{"student_id": "S001", "name": "Ayesha Khan", "grades": {"class_8": {"Math": 88, "Science": 72, "English": 65, "Social_Studies": 60, "Biology": 45}, "class_9": {"Math": 91, "Physics": 85, "Chemistry": 80, "English": 68, "Biology": 50}, "class_10": {"Math": 93, "Physics": 89, "Chemistry": 82, "English": 70, "Biology": 55}}}
{"student_id": "S002", "name": "Bilal Ahmed", "grades": {"class_8": {"Math": 55, "Science": 60, "English": 78, "Social_Studies": 82, "Economics": 85}, "class_9": {"Math": 58, "Accountancy": 88, "Business_Studies": 84, "English": 80, "Economics": 90}, "class_10": {"Math": 60, "Accountancy": 91, "Business_Studies": 87, "English": 82, "Economics": 93}}}
{"student_id": "S003", "name": "Sara Malik", "grades": {"class_8": {"Math": 70, "Science": 80, "English": 65, "Biology": 88, "Chemistry": 82}, "class_9": {"Math": 68, "Biology": 91, "Chemistry": 85, "Physics": 72, "English": 67}, "class_10": {"Math": 65, "Biology": 93, "Chemistry": 87, "Physics": 70, "English": 69}}}
```

---

## 5. Output Format

```
========================================
STUDENT CAREER GUIDANCE REPORT
========================================
Student       : Ayesha Khan (S001)
Recommended   : Science (PCM)
Interest Meter: 87 / 100

Justification :
  - Math avg (Class 8–10): 90.7
  - Physics avg (Class 9–10): 87.0
  - Chemistry avg (Class 9–10): 81.0
  - PCM cluster score significantly leads over Biology and Commerce clusters.

Review Result :
  ✅ Marks SUPPORT the recommendation.
  - Biology avg: 50.0 — too low for Biology stream.
  - Commerce signals absent; Econ/Accountancy not in data.
  - PCM marks are consistent and high across all 3 classes.

Response saved to: /prev_resp/S001_20240219_143200.json
========================================
```

---

## 6. Response Storage

After **every** request + review cycle:

```
/prev_resp/
└── {student_id}_{YYYYMMDD_HHMMSS}.json
```

### Stored File Structure

```json
{
  "request": {
    "student_id": "S001",
    "name": "Ayesha Khan",
    "grades": { ... }
  },
  "response": {
    "recommended_stream": "Science (PCM)",
    "interest_meter": 87,
    "justification": "...",
    "review_verdict": "SUPPORTED",
    "review_notes": "..."
  },
  "timestamp": "2024-02-19T14:32:00Z"
}
```

---

## 7. Project Structure

```
student_career_guidance/
├── main.py                    # Entry point
├── agents/
│   ├── data_ingestion.py      # DataIngestionAgent
│   ├── marks_analysis.py      # MarksAnalysisAgent
│   ├── recommendation.py      # RecommendationAgent
│   └── review.py              # ReviewAgent
├── data/
│   └── students.jsonl         # Sample student data
├── utils/
│   ├── grok_client.py         # Grok.ai API wrapper
│   └── storage.py             # Saves to /prev_resp/
├── prev_resp/                 # Auto-created; stores all past responses
└── SDD.md                     # This file
```

---

## 8. Agent Flow

```
students.jsonl
      │
      ▼
DataIngestionAgent
  → Loads student record, structures grade data
      │
      ▼
MarksAnalysisAgent
  → Computes cluster scores (Biology / PCM / Commerce)
      │
      ▼
RecommendationAgent (Grok.ai)
  → Picks top stream
  → Computes Interest Meter (0–100)
      │
      ▼
ReviewAgent (Grok.ai)
  → Validates: do the marks actually support this recommendation?
  → Flags mismatches
      │
      ▼
Output to console + save to /prev_resp/
```

---

## 9. Stream Classification Rules

| Stream | Key Subjects (must score well) | Disqualifying Signals |
|---|---|---|
| Biology | Biology, Chemistry, Life/Env Science | Math < 50 consistently |
| Science (PCM) | Math, Physics, Chemistry | Biology dominant, Commerce subjects high |
| Commerce | Economics, Accountancy, Business Studies | No Commerce subjects in record at all |

If no Commerce subjects exist in data → Commerce is **ineligible** for recommendation.

---

## 10. Interest Meter Logic

```python
cluster_score = weighted_avg(relevant_subjects)
second_best_score = second_highest_cluster_score

gap = cluster_score - second_best_score
confidence_boost = min(gap * 0.5, 15)  # max 15 point boost

interest_meter = int((cluster_score / 100) * 85 + confidence_boost)
interest_meter = min(interest_meter, 100)
```

**Interpretation:**
- 85–100 → Strong natural fit
- 70–84 → Good fit, some variance
- 55–69 → Leaning toward, not definitive
- Below 55 → Inconclusive; manual counseling recommended

---

## 11. Constraints

- Only Classes 8, 9, 10 data is used. No other input.
- No internet retrieval / RAG. Grok.ai used for reasoning only.
- Recommendation is locked to exactly one of: `Biology`, `Science`, `Commerce`.
- `/prev_resp/` subfolder created automatically if it doesn't exist.
- Each response file is independent; no overwriting.

---

## 12. Test Criteria

| Test | Pass Condition |
|---|---|
| PCM student (Math/Physics/Chem dominant) | Recommends Science, interest meter ≥ 75 |
| Biology student (Bio/Chem dominant) | Recommends Biology, interest meter ≥ 75 |
| Commerce student (Econ/Accounts dominant) | Recommends Commerce, interest meter ≥ 75 |
| Mixed/unclear marks | Interest meter < 65; no false confidence |
| Review catches mismatch | ReviewAgent flags if recommendation contradicts marks |
| Storage check | `/prev_resp/` file created after every run with correct structure |

---

*SDD Version: 1.0 | Scope: Class 8–10 Career Guidance | Streams: Biology, Science, Commerce*
