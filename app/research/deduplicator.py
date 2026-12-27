from sqlalchemy.orm import Session
from app.models.company import Source


def is_duplicate_source(db: Session, company_id: int, canonical_url: str, content_hash: str) -> bool:
    existing = (
        db.query(Source)
        .filter(
            Source.company_id == company_id,
            (Source.canonical_url == canonical_url) | (Source.content_hash == content_hash),
        )
        .first()
    )
    return existing is not None
