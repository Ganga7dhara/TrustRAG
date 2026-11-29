
"""Validation for reproducible TrustRAG research experiments.

Compatible with Windows and Linux.
Does not modify existing evaluation datasets.
"""

from uuid import UUID

from evaluation.dataset import load_dataset


def _valid_uuid(value):
    try:
        UUID(str(value))
        return True
    except (ValueError, TypeError, AttributeError):
        return False


def validate_experiment_dataset(
    document_id,
    available_chunk_ids=None,
    minimum_questions=1,
):
    """Validate independently reviewed ground-truth questions.

    Args:
        document_id: UUID of the research document.
        available_chunk_ids: Optional collection of actual document chunk IDs.
        minimum_questions: Minimum number of usable verified questions.

    Returns:
        Validation summary and eligible verified questions.

    Raises:
        ValueError: If dataset structure or verified labels are invalid.
        FileNotFoundError: If the dataset does not exist.
    """

    if not _valid_uuid(document_id):
        raise ValueError("Invalid document ID")

    if (
        isinstance(minimum_questions, bool)
        or not isinstance(minimum_questions, int)
        or minimum_questions < 1
    ):
        raise ValueError("minimum_questions must be a positive integer")

    dataset = load_dataset(document_id)

    if not isinstance(dataset, dict):
        raise ValueError("Dataset must be a JSON object")

    if dataset.get("document_id") != str(UUID(str(document_id))):
        raise ValueError("Dataset document ID mismatch")

    questions = dataset.get("questions")

    if not isinstance(questions, list):
        raise ValueError("Dataset questions must be a list")

    available_ids = None

    if available_chunk_ids is not None:
        available_ids = set(available_chunk_ids)

    seen_question_ids = set()
    seen_queries = set()

    verified_questions = []
    excluded_questions = []

    for index, question in enumerate(questions, start=1):

        if not isinstance(question, dict):
            raise ValueError(
                f"Question {index} must be a JSON object"
            )

        question_id = question.get("question_id")

        if not _valid_uuid(question_id):
            raise ValueError(
                f"Question {index} has an invalid question_id"
            )

        normalized_id = str(UUID(str(question_id)))

        if normalized_id in seen_question_ids:
            raise ValueError("Duplicate question ID detected")

        seen_question_ids.add(normalized_id)

        query = question.get("query")
        reference_answer = question.get("reference_answer")

        if not isinstance(query, str) or not query.strip():
            raise ValueError(
                f"Question {index} has an empty query"
            )

        normalized_query = query.strip().casefold()

        if normalized_query in seen_queries:
            raise ValueError(
                f"Duplicate query detected: {query}"
            )

        seen_queries.add(normalized_query)

        if (
            not isinstance(reference_answer, str)
            or not reference_answer.strip()
        ):
            raise ValueError(
                f"Question {index} has no reference answer"
            )

        verified = question.get("verified", False)

        if not isinstance(verified, bool):
            raise ValueError(
                f"Question {index} has an invalid verified flag"
            )

        if not verified:
            excluded_questions.append({
                "question_id": normalized_id,
                "reason": "Not independently verified",
            })
            continue

        relevant_ids = question.get("relevant_chunk_ids", [])

        if not isinstance(relevant_ids, list) or not relevant_ids:
            raise ValueError(
                f"Verified question {index} requires relevant chunk IDs"
            )

        if any(
            isinstance(chunk_id, bool)
            or not isinstance(chunk_id, int)
            or chunk_id < 0
            for chunk_id in relevant_ids
        ):
            raise ValueError(
                f"Question {index} has invalid chunk IDs"
            )

        if len(relevant_ids) != len(set(relevant_ids)):
            raise ValueError(
                f"Question {index} has duplicate chunk IDs"
            )

        if available_ids is not None:
            missing_ids = set(relevant_ids) - available_ids

            if missing_ids:
                raise ValueError(
                    f"Question {index} references missing chunks: "
                    f"{sorted(missing_ids)}"
                )

        supporting_pages = question.get("supporting_pages", [])

        if not isinstance(supporting_pages, list):
            raise ValueError(
                f"Question {index} has invalid supporting_pages"
            )

        verified_questions.append(question)

    if len(verified_questions) < minimum_questions:
        raise ValueError(
            "Insufficient verified questions: "
            f"found {len(verified_questions)}, "
            f"required {minimum_questions}"
        )

    return {
        "status": "validated",
        "document_id": str(UUID(str(document_id))),
        "total_questions": len(questions),
        "verified_questions_count": len(verified_questions),
        "excluded_questions_count": len(excluded_questions),
        "verified_questions": verified_questions,
        "excluded_questions": excluded_questions,
        "chunk_references_checked": available_ids is not None,
        "ready_for_experiment": True,
    }
