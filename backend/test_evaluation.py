
from evaluation.metrics import calculate_metrics

results = [
    {"correct": True, "latency_ms": 1200},
    {"correct": False, "latency_ms": 1800},
    {"correct": True, "latency_ms": 1500}
]

metrics = calculate_metrics(results)

print(metrics)

assert metrics["total_questions"] == 3
assert metrics["labeled_questions"] == 3
assert metrics["correct_answers"] == 2
assert metrics["accuracy"] == 0.6667
assert metrics["average_latency_ms"] == 1500.0

print("EVALUATION METRICS TEST: PASS")
