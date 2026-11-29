
"""
TrustRAG PDF Storage

Portable PDF storage helpers for Windows and Linux.
"""

from pathlib import Path
from uuid import UUID

from config import settings


UPLOAD_DIR = settings.upload_dir

MAX_UPLOAD_SIZE = 10 * 1024 * 1024

PDF_SIGNATURE = b"%PDF-"


def get_pdf_path(document_id):
    """
    Generate a safe, document-specific PDF path.
    """

    try:
        safe_id = str(UUID(str(document_id)))
    except (ValueError, TypeError, AttributeError) as error:
        raise ValueError(
            "Invalid document ID"
        ) from error

    return UPLOAD_DIR / f"{safe_id}.pdf"


def ensure_upload_directory():
    """
    Create the configured upload directory.
    """
    UPLOAD_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


def validate_pdf_filename(filename):
    """
    Check that an uploaded filename has a PDF extension.
    """

    if (
        not filename
        or not filename.lower().endswith(".pdf")
    ):
        raise ValueError(
            "Only PDF files are allowed"
        )


def validate_pdf_signature(file_path):
    """
    Check the PDF file signature.

    This is an initial format check, not full
    PDF validation or malware scanning.
    """

    path = Path(file_path)

    with path.open("rb") as file:
        signature = file.read(5)

    if signature != PDF_SIGNATURE:
        raise ValueError(
            "Invalid PDF file"
        )


def delete_pdf(document_id):
    """
    Remove a document-specific PDF if present.
    """

    path = get_pdf_path(document_id)
    path.unlink(missing_ok=True)
