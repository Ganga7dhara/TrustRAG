
def calculate_metrics(results):
    """
    results: list of dictionaries containing:
      - correct: True, False, or None
      - latency_ms: measured elapsed time

    None means correctness has not been evaluated.
    """

    total = len(results)

    labeled = [
        item for item in results
        if item.get("correct") is not None
    ]

    correct = sum(
        item["correct"] is True
        for item in labeled
    )

    latencies = [
        float(item["latency_ms"])
        for item in results
        if item.get("latency_ms") is not None
    ]

    return {
        "total_questions": total,
        "labeled_questions": len(labeled),
        "correct_answers": correct,
        "accuracy": (
            round(correct / len(labeled), 4)
            if labeled else None
        ),
        "average_latency_ms": (
            round(sum(latencies) / len(latencies), 2)
            if latencies else None
        )
    }
