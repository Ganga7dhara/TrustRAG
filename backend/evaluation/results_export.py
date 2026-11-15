
import csv
import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4


BASE_DIR = Path(__file__).resolve().parent.parent

RESULTS_DIR = BASE_DIR.parent / "data" / "evaluation" / "results"

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)


def export_results(comparison, document_id):
    """
    Export evaluation comparison results to
    JSON and CSV files.

    Unreviewed correctness labels remain empty.
    """

    if not isinstance(comparison, dict):
        raise ValueError(
            "Comparison must be a dictionary."
        )

    results = comparison.get("results", {})

    if not isinstance(results, dict):
        raise ValueError(
            "Comparison results must be a dictionary."
        )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S")

    export_id = str(uuid4())[:8]

    filename = f"evaluation_{timestamp}_{export_id}"

    json_path = RESULTS_DIR / f"{filename}.json"
    csv_path = RESULTS_DIR / f"{filename}.csv"

    # Export the complete comparison.
    with json_path.open("w", encoding="utf-8") as file:
        json.dump(
            {
                "document_id": document_id,
                "exported_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "comparison": comparison
            },
            file,
            indent=2,
            ensure_ascii=False
        )

    # Export a flat table for research analysis.
    columns = [
        "system",
        "query",
        "answer",
        "correct",
        "latency_ms",
        "retrieved_chunks",
        "supported_claims",
        "unsupported_claims",
        "contradicted_claims",
        "heuristic_score",
        "assessment"
    ]

    with csv_path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns
        )

        writer.writeheader()

        for system, items in results.items():

            for item in items:

                verification = (
                    item.get("verification") or {}
                )

                confidence = (
                    item.get("confidence") or {}
                )

                writer.writerow({
                    "system": system,
                    "query": item.get("query", ""),
                    "answer": item.get("answer", ""),
                    "correct": (
                        item.get("correct")
                        if item.get("correct") is not None
                        else ""
                    ),
                    "latency_ms": item.get(
                        "latency_ms", ""
                    ),
                    "retrieved_chunks": item.get(
                        "retrieved_chunks", ""
                    ),
                    "supported_claims": verification.get(
                        "supported_claims", ""
                    ),
                    "unsupported_claims": verification.get(
                        "unsupported_claims", ""
                    ),
                    "contradicted_claims": verification.get(
                        "contradicted_claims", ""
                    ),
                    "heuristic_score": confidence.get(
                        "heuristic_score", ""
                    ),
                    "assessment": confidence.get(
                        "assessment", ""
                    )
                })

    return {
        "status": "success",
        "json_path": str(json_path),
        "csv_path": str(csv_path),
        "export_id": export_id
    }
