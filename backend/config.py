
"""
TrustRAG centralized configuration.

Supports Windows development and Linux deployment.
No operating-system-specific paths are hardcoded.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BACKEND_DIR.parent

load_dotenv(BACKEND_DIR / ".env", override=False)


def get_path(env_name, default):
    """Resolve configured paths across Windows and Linux."""
    value = os.getenv(env_name)

    if not value:
        return default.resolve()

    path = Path(os.path.expandvars(value)).expanduser()

    if not path.is_absolute():
        path = PROJECT_DIR / path

    return path.resolve()


def get_integer(env_name, default, minimum=1):
    value = int(os.getenv(env_name, str(default)))

    if value < minimum:
        raise ValueError(
            f"{env_name} must be at least {minimum}"
        )

    return value


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_env: str

    project_dir: Path
    data_dir: Path
    upload_dir: Path
    index_dir: Path
    evaluation_dir: Path
    export_dir: Path

    ollama_host: str
    ollama_model: str

    retrieval_top_k: int


def load_settings():
    data_dir = get_path(
        "TRUSTRAG_DATA_DIR",
        PROJECT_DIR / "data",
    )

    return Settings(
        app_name="TrustRAG",
        app_env=os.getenv(
            "APP_ENV", "development"
        ),
        project_dir=PROJECT_DIR,
        data_dir=data_dir,
        upload_dir=get_path(
            "TRUSTRAG_UPLOAD_DIR",
            data_dir / "uploads",
        ),
        index_dir=get_path(
            "TRUSTRAG_INDEX_DIR",
            data_dir / "indexes",
        ),
        evaluation_dir=get_path(
            "TRUSTRAG_EVALUATION_DIR",
            data_dir / "evaluation",
        ),
        export_dir=get_path(
            "TRUSTRAG_EXPORT_DIR",
            PROJECT_DIR / "research" / "exports",
        ),
        ollama_host=os.getenv(
            "OLLAMA_HOST",
            "http://127.0.0.1:11434",
        ),
        ollama_model=os.getenv(
            "OLLAMA_MODEL",
            "llama3.2:1b",
        ),
        retrieval_top_k=get_integer(
            "RETRIEVAL_TOP_K", 5
        ),
    )


settings = load_settings()
