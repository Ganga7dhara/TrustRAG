"""Compare three answer-generation systems without assuming correctness."""
import time
from evaluation.baseline import vanilla_llm, dense_rag
from evaluation.metrics import calculate_metrics


def evaluate_systems(questions, dense_retriever, trustrag_runner):
    """Evaluate the same questions using vanilla LLM, dense RAG and TrustRAG.

    dense_retriever(query) returns evidence chunks.
    trustrag_runner(query) returns a dictionary with an answer.
    Human correctness labels are not inferred automatically.
    """
    results = {'vanilla_llm': [], 'dense_rag': [], 'trustrag': []}
    for question in questions:
        query = question['query']
        metadata = {
            'question_id': question.get('question_id'),
            'reference_answer': question.get('reference_answer'),
        }
        vanilla_result = vanilla_llm(query)
        results['vanilla_llm'].append({
            **metadata, 'query': query, 'answer': vanilla_result['answer'],
            'correct': None, 'latency_ms': vanilla_result['latency_ms'],
        })
        dense_start = time.perf_counter()
        evidence = dense_retriever(query)
        dense_result = dense_rag(query, evidence)
        results['dense_rag'].append({
            **metadata, 'query': query, 'answer': dense_result['answer'],
            'correct': None, 'retrieved_chunks': len(evidence),
            'retrieved_chunk_ids': [item.get('chunk_id') for item in evidence
                                    if isinstance(item, dict)],
            'latency_ms': round((time.perf_counter() - dense_start) * 1000, 2),
        })
        trust_start = time.perf_counter()
        trust_result = trustrag_runner(query)
        results['trustrag'].append({
            **metadata, 'query': query, 'answer': trust_result['answer'],
            'correct': None, 'verification': trust_result.get('verification'),
            'confidence': trust_result.get('confidence'),
            'sources': trust_result.get('sources', []),
            'latency_ms': round((time.perf_counter() - trust_start) * 1000, 2),
        })
    summary = {system: calculate_metrics(items) for system, items in results.items()}
    return {'results': results, 'summary': summary,
            'note': 'Accuracy is not calculated until answers receive independent correctness labels.'}
