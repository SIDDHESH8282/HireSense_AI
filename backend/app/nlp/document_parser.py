"""
Document parsing for PDF (PyMuPDF) and DOCX (python-docx).
Handles corrupted, password-protected, and empty/scanned documents gracefully.
"""

from pathlib import Path
from typing import Tuple

import docx
import fitz  # PyMuPDF


class DocumentParseError(Exception):
    """Raised when a document cannot be parsed or contains no extractable text."""


def extract_text_from_pdf(file_path: Path) -> Tuple[str, list[str]]:
    warnings: list[str] = []
    try:
        raw_bytes = file_path.read_bytes()
        if not raw_bytes.startswith(b"%PDF"):
            raise DocumentParseError("Failed to open PDF file: invalid PDF header or corrupted file.")
        doc = fitz.open(stream=raw_bytes, filetype="pdf")
    except DocumentParseError:
        raise
    except Exception as exc:
        raise DocumentParseError(f"Failed to open PDF file (corrupted or invalid format): {exc}") from exc

    try:
        if doc.is_encrypted:
            raise DocumentParseError("PDF file is password-protected and cannot be parsed.")
        if doc.page_count == 0:
            raise DocumentParseError("PDF file contains no pages.")
        pages: list[str] = []
        for page in doc:
            pages.append(page.get_text("text"))
        text = "\n".join(pages).strip()
        if not text:
            raise DocumentParseError(
                "No extractable text found in PDF. The file may be empty or a scanned image."
            )
        if len(text) < 100:
            warnings.append("Very little text extracted; resume may be incomplete or partially scanned.")
        return text, warnings
    finally:
        doc.close()


def extract_text_from_docx(file_path: Path) -> Tuple[str, list[str]]:
    warnings: list[str] = []
    try:
        doc = docx.Document(str(file_path))
    except Exception as exc:
        raise DocumentParseError(f"Failed to open DOCX file (corrupted or invalid format): {exc}") from exc

    parts: list[str] = []
    for para in doc.paragraphs:
        if para.text and para.text.strip():
            parts.append(para.text.strip())

    # Also extract text from tables (common in structured resumes)
    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip().replace("\n", " ") for cell in row.cells if cell.text.strip()]
            # Deduplicate merged adjacent cells
            deduped: list[str] = []
            for cell_text in row_cells:
                if not deduped or deduped[-1] != cell_text:
                    deduped.append(cell_text)
            if deduped:
                parts.append(" | ".join(deduped))

    text = "\n".join(parts).strip()
    if not text:
        raise DocumentParseError("No extractable text found in DOCX file.")
    if len(text) < 100:
        warnings.append("Very little text extracted; resume may be incomplete.")
    return text, warnings


def extract_document_text(file_path: Path, ext: str) -> Tuple[str, list[str]]:
    ext_low = ext.lower()
    if ext_low == ".pdf":
        return extract_text_from_pdf(file_path)
    if ext_low == ".docx":
        return extract_text_from_docx(file_path)
    raise DocumentParseError(f"Unsupported file extension: {ext}")
