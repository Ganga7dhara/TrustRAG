
from evaluation.baseline import vanilla_llm

print("Testing Vanilla LLM...")

result = vanilla_llm(
    "What is retrieval-augmented generation?"
)

print("\nModel answer:")
print(result["answer"])

print("\nLatency:")
print(result["latency_ms"], "ms")

assert result["answer"].strip()

print("\nBASELINE TEST: PASS")
