"""Vanilla and dense RAG baselines using the configured Ollama service."""
import os
import time
import requests
from config import settings

OLLAMA_BASE_URL = settings.ollama_host.rstrip('/')
OLLAMA_MODEL = settings.ollama_model
OLLAMA_TIMEOUT = int(os.getenv('OLLAMA_TIMEOUT', '180'))


def call_ollama(prompt):
    response = requests.post(
        f'{OLLAMA_BASE_URL}/api/generate',
        json={'model': OLLAMA_MODEL, 'prompt': prompt, 'stream': False,
              'options': {'temperature': 0}},
        timeout=OLLAMA_TIMEOUT,
    )
    response.raise_for_status()
    answer = response.json().get('response', '')
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError('Ollama returned an empty answer')
    return answer.strip()


def vanilla_llm(query):
    start = time.perf_counter()
    prompt = ('Answer the following question accurately. '
              'If you do not know, say you do not know.\n\n'
              f'Question: {query}\n\nAnswer:')
    answer = call_ollama(prompt)
    return {'system': 'vanilla_llm', 'answer': answer,
            'latency_ms': round((time.perf_counter() - start) * 1000, 2)}


def dense_rag(query, evidence):
    start = time.perf_counter()
    context = '\n\n'.join(
        str(item.get('text') or item.get('content') or '')
        for item in evidence if isinstance(item, dict)
    )
    prompt = ('Answer the question using only the context below. '
              'If the context does not contain the answer, '
              'say there is insufficient information.\n\n'
              f'Context:\n{context}\n\nQuestion: {query}\n\nAnswer:')
    answer = call_ollama(prompt)
    return {'system': 'dense_rag', 'answer': answer,
            'retrieved_chunks': len(evidence),
            'latency_ms': round((time.perf_counter() - start) * 1000, 2)}
