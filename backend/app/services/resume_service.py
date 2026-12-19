"""
Service layer for resume ingestion, deduplication, parsing, persistence, and safe deletion.
"""

import logging
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    build_stored_filename,
    compute_sha256,
    safe_resolve_upload_path,
    sanitize_filename,
    validate_upload,
)
from app.models.models import Candidate, CandidateSkill, Resume
from app.nlp.document_parser import DocumentParseError, extract_document_text
from app.nlp.resume_parser import parse_resume_text

logger = logging.getLogger(__name__)


def process_resume_bytes(
    db: Session,
    original_filename: str,
    content_type: str | None,
    content: bytes,
    is_demo: bool = False,
) -> tuple[Resume, Candidate, bool]:
    """
    Validate, deduplicate, persist, parse, and extract skills for a single resume.
    Returns (resume, candidate, is_duplicate).
    """
    settings = get_settings()
    safe_orig = sanitize_filename(original_filename)
    ext = validate_upload(safe_orig, content_type, content, settings.max_upload_bytes)

    file_hash = compute_sha256(content)
    existing = db.query(Resume).filter(Resume.file_hash == file_hash).first()
    if existing and existing.candidate:
        return existing, existing.candidate, True

    stored_name = build_stored_filename(ext)
    dest_path = safe_resolve_upload_path(settings.upload_path, stored_name)

    try:
        dest_path.write_bytes(content)
        raw_text, warnings = extract_document_text(dest_path, ext)
    except DocumentParseError as exc:
        try:
            if dest_path.exists():
                dest_path.unlink(missing_ok=True)
        except OSError:
            logger.warning("Could not immediately delete invalid upload file: %s", stored_name)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        if dest_path.exists():
            dest_path.unlink(missing_ok=True)
        logger.exception("Unexpected error processing uploaded file")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to store or process uploaded resume.",
        ) from exc

    parsed = parse_resume_text(raw_text)
    parse_status = "warning" if warnings else "parsed"

    resume = Resume(
        original_filename=safe_orig,
        stored_filename=stored_name,
        file_hash=file_hash,
        file_ext=ext,
        mime_type=content_type,
        file_size_bytes=len(content),
        raw_text=raw_text,
        char_count=len(raw_text),
        parse_status=parse_status,
        parse_warnings=warnings,
        is_demo=is_demo,
    )
    db.add(resume)
    db.flush()

    candidate = Candidate(
        resume_id=resume.id,
        full_name=parsed["full_name"],
        email=parsed["email"],
        phone=parsed["phone"],
        summary=parsed["summary"],
        education=parsed["education"],
        experience=parsed["experience"],
        projects=parsed["projects"],
        certifications=parsed["certifications"],
        technologies=parsed["technologies"],
        estimated_experience_years=parsed["estimated_experience_years"],
        is_demo=is_demo,
    )
    db.add(candidate)
    db.flush()

    for sk in parsed["skills"]:
        db.add(
            CandidateSkill(
                candidate_id=candidate.id,
                skill_name=sk["skill_name"],
                category=sk["category"],
                match_type=sk["match_type"],
                is_explicit=sk["is_explicit"],
                confidence=sk["confidence"],
                evidence=sk["evidence"],
            )
        )

    db.commit()
    db.refresh(resume)
    db.refresh(candidate)
    logger.info("Processed resume id=%s ext=%s skills=%s", resume.id, ext, len(parsed["skills"]))
    return resume, candidate, False


async def process_upload_file(db: Session, upload: UploadFile) -> tuple[Resume, Candidate, bool]:
    settings = get_settings()
    content = await upload.read(settings.max_upload_bytes + 1)
    return process_resume_bytes(
        db=db,
        original_filename=upload.filename or "resume",
        content_type=upload.content_type,
        content=content,
        is_demo=False,
    )


def delete_resume_and_file(db: Session, resume: Resume) -> None:
    settings = get_settings()
    try:
        path = safe_resolve_upload_path(settings.upload_path, resume.stored_filename)
        if path.exists():
            path.unlink()
    except Exception:
        logger.warning("Could not remove file for resume id=%s from disk", resume.id)

    db.delete(resume)
    db.commit()
    logger.info("Deleted resume id=%s", resume.id)
