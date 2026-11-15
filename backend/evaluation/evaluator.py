
import time

from evaluation.baseline import (
    vanilla_llm,
    dense_rag
)

from evaluation.metrics import calculate_metrics


def evaluate_systems(
    questions,
    dense_retriever,
    trustrag_runner
):
    """
    Compare three systems on the same questions.

    dense_retriever(query) -> list of evidence chunks

    trustrag_runner(query) -> dictionary containing
    at least an 'answer' field.

    Correctness is intentionally not inferred
    from model-generated answers.
    """

    results = {
        "vanilla_llm": [],
        "dense_rag": [],
        "trustrag": []
    }

    for question in questions:

        query = question["query"]

        # Baseline 1
        vanilla_result = vanilla_llm(query)

        results["vanilla_llm"].append({
            "query": query,
            "answer": vanilla_result["answer"],
            "correct": None,
            "latency_ms": vanilla_result["latency_ms"]
        })

        # Baseline 2
        dense_start = time.perf_counter()

        evidence = dense_retriever(query)

        dense_result = dense_rag(
            query,
            evidence
        )

        results["dense_rag"].append({
            "query": query,
            "answer": dense_result["answer"],
            "correct": None,
            "retrieved_chunks": len(evidence),
            "latency_ms": round(
                (time.perf_counter() - dense_start)
                * 1000,
                2
            )
        })

        # Proposed TrustRAG
        trust_start = time.perf_counter()

        trust_result = trustrag_runner(query)

        results["trustrag"].append({
            "query": query,
            "answer": trust_result["answer"],
            "correct": None,
            "verification": trust_result.get(
                "verification"
            ),
            "confidence": trust_result.get(
                "confidence"
            ),
            "latency_ms": round(
                (time.perf_counter() - trust_start)
                * 1000,
                2
            )
        })

    summary = {
        system: calculate_metrics(items)
        for system, items in results.items()
    }

    return {
        "results": results,
        "summary": summary,
        "note": (
            "Accuracy is not calculated until "
            "answers receive independent "
            "correctness labels."
        )
    }
