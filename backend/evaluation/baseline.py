
import os
import time
import requests

from dotenv import load_dotenv

load_dotenv()

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://127.0.0.1:11434"
).rstrip("/")

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "llama3.2:1b"
)

OLLAMA_TIMEOUT = int(
    os.getenv("OLLAMA_TIMEOUT", "180")
)


def call_ollama(prompt):
    """
    Generate a response using the local Ollama model.
    """

    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/generate",
        json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0
            }
        },
        timeout=OLLAMA_TIMEOUT
    )

    response.raise_for_status()

    return response.json().get(
        "response",
        ""
    ).strip()


def vanilla_llm(query):
    """
    Baseline 1: Answer without document retrieval.
    """

    start = time.perf_counter()

    prompt = (
        "Answer the following question accurately. "
        "If you do not know, say you do not know.\n\n"
        f"Question: {query}\n\nAnswer:"
    )

    answer = call_ollama(prompt)

    return {
        "system": "vanilla_llm",
        "answer": answer,
        "latency_ms": round(
            (time.perf_counter() - start) * 1000,
            2
        )
    }


def dense_rag(query, evidence):
    """
    Baseline 2: Answer using dense retrieval evidence.
    """

    start = time.perf_counter()

    context = "\n\n".join(
        str(
            item.get("text")
            or item.get("content")
            or ""
        )
        for item in evidence
    )

    prompt = (
        "Answer the question using only the context below. "
        "If the context does not contain the answer, "
        "say there is insufficient information.\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {query}\n\nAnswer:"
    )

    answer = call_ollama(prompt)

    return {
        "system": "dense_rag",
        "answer": answer,
        "retrieved_chunks": len(evidence),
        "latency_ms": round(
            (time.perf_counter() - start) * 1000,
            2
        )
    }
