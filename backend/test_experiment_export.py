
"""
Test TrustRAG research experiment CSV export.

Uses synthetic evaluation results.
"""

import csv
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
from tempfile import TemporaryDirectory

from evaluation.aggregate_metrics import (
    calculate_aggregate_metrics,
)
from evaluation.experiment_export import (
    export_ablation_results,
)


def make_configuration(chunk_ids, precision, recall, rr, ndcg):
    return {
        "retrieved_chunk_ids": chunk_ids,
        "metrics": {
            "precision_at_k": precision,
            "recall_at_k": recall,
            "reciprocal_rank": rr,
            "ndcg_at_k": ndcg,
            "k": 5,
        },
    }


def test_experiment_export():

    document_id = str(uuid4())

    results = [
        {
            "question_id": "test-question-1",
            "query": "What is the research objective?",
            "top_k": 5,
            "configurations": {
                "bm25": make_configuration(
                    [6, 10, 3, 9, 1],
                    0.4, 1.0, 0.3333, 0.5438,
                ),
                "dense": make_configuration(
                    [1, 10, 7, 6, 0],
                    0.2, 0.5, 1.0, 0.6131,
                ),
                "hybrid_rrf": make_configuration(
                    [10, 6, 1, 7, 9],
                    0.2, 0.5, 0.3333, 0.3066,
                ),
                "hybrid_rrf_reranked": make_configuration(
                    [10, 1, 8, 2, 5],
                    0.2, 0.5, 0.5, 0.3869,
                ),
            },
        },
    ]

    aggregate = calculate_aggregate_metrics(
        results
    )

    # Keep test exports out of the real research folder.
    with TemporaryDirectory() as temp_dir:
        with patch(
            "evaluation.experiment_export.EXPORT_DIR",
            Path(temp_dir),
        ):
            export = export_ablation_results(
                document_id=document_id,
                evaluation_results=results,
                aggregate_metrics=aggregate,
            )

            question_csv = Path(
                export["question_csv_path"]
            )

            aggregate_csv = Path(
                export["aggregate_csv_path"]
            )

            assert export["status"] == "success"
            assert export["question_rows"] == 4
            assert export["aggregate_rows"] == 4

            assert question_csv.exists()
            assert aggregate_csv.exists()

            with question_csv.open(
                "r",
                encoding="utf-8-sig",
                newline="",
            ) as file:
                question_rows = list(
                    csv.DictReader(file)
                )

            with aggregate_csv.open(
                "r",
                encoding="utf-8-sig",
                newline="",
            ) as file:
                aggregate_rows = list(
                    csv.DictReader(file)
                )

            assert len(question_rows) == 4
            assert len(aggregate_rows) == 4

            bm25 = next(
                row
                for row in aggregate_rows
                if row["method"] == "bm25"
            )

            assert float(
                bm25["recall_at_k"]
            ) == 1.0

            print(
                "Experiment CSV export test passed!"
            )
            print(
                "Question rows:",
                len(question_rows),
            )
            print(
                "Aggregate rows:",
                len(aggregate_rows),
            )


if __name__ == "__main__":
    test_experiment_export()
