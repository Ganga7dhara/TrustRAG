
from verification.evidence_checker import verify_answer

evidence = [
    {
        "chunk_id": 1,
        "page_number": 1,
        "text": (
            "Hybrid retrieval combines sparse keyword-based "
            "retrieval and dense semantic retrieval. "
            "Hybrid retrieval does not guarantee perfect "
            "factual accuracy. "
            "The system uses both retrieval methods."
        )
    }
]

test_cases = [
    {
        "name": "SUPPORTED TEST",
        "answer": (
            "Hybrid retrieval combines sparse keyword-based "
            "retrieval and dense semantic retrieval."
        ),
        "expected": "supported"
    },
    {
        "name": "UNSUPPORTED TEST",
        "answer": (
            "Hybrid retrieval was invented in 1995 "
            "by a researcher named John Smith."
        ),
        "expected": "unsupported"
    },
    {
        "name": "CONTRADICTED TEST",
        "answer": (
            "Hybrid retrieval guarantees perfect "
            "factual accuracy."
        ),
        "expected": "contradicted"
    }
]

passed = 0

for case in test_cases:
    print("\n" + "=" * 55)
    print(case["name"])

    result = verify_answer(
        case["answer"],
        evidence
    )

    if not result["claims"]:
        print("ERROR: No claims extracted")
        continue

    verdict = result["claims"][0]
    actual = verdict["label"]

    print("Expected:", case["expected"])
    print("Actual:  ", actual)

    if actual == case["expected"]:
        print("Result: PASS")
        passed += 1
    else:
        print("Result: FAIL")

    print("Reason:", verdict["reason"])
    print(
        "Verification method:",
        verdict.get("verification_method")
    )

print("\n" + "=" * 55)
print(f"TOTAL: {passed}/{len(test_cases)} tests passed")
