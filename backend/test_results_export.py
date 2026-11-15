
from uuid import uuid4
from pathlib import Path
import csv
import json

from evaluation.results_export import export_results


document_id = str(uuid4())

comparison = {
    "results": {
        "vanilla_llm": [
            {
                "query": "What is hybrid retrieval?",
                "answer": "It combines retrieval methods.",
                "correct": None,
                "latency_ms": 1200
            }
        ],
        "dense_rag": [
            {
                "query": "What is hybrid retrieval?",
                "answer": (
                    "It combines sparse and dense retrieval."
                ),
                "correct": True,
                "latency_ms": 1500,
                "retrieved_chunks": 3
            }
        ],
        "trustrag": [
            {
                "query": "What is hybrid retrieval?",
                "answer": (
                    "Hybrid retrieval combines sparse "
                    "and dense retrieval."
                ),
                "correct": None,
                "latency_ms": 1800,
                "verification": {
                    "supported_claims": 1,
                    "unsupported_claims": 0,
                    "contradicted_claims": 0
                },
                "confidence": {
                    "heuristic_score": 0.85,
                    "assessment": "strong_evidence_indicators"
                }
            }
        ]
    }
}

result = export_results(
    comparison,
    document_id
)

json_path = Path(result["json_path"])
csv_path = Path(result["csv_path"])

assert json_path.exists()
assert csv_path.exists()

with json_path.open(
    "r",
    encoding="utf-8"
) as file:
    saved_json = json.load(file)

assert saved_json["document_id"] == document_id

with csv_path.open(
    "r",
    encoding="utf-8-sig",
    newline=""
) as file:
    rows = list(csv.DictReader(file))

assert len(rows) == 3
assert rows[0]["correct"] == ""
assert rows[1]["correct"] == "True"

print("RESULTS EXPORT TEST: PASS")
print("JSON:", json_path)
print("CSV:", csv_path)
print("Exported rows:", len(rows))
