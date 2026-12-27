import hashlib
import json
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.models.system import ResearchCache


def build_ai_cache_key(
    provider: str,
    model: str,
    prompt_version: str,
    input_content: str,
    seller_profile_version: int,
    config_dict: dict | None = None,
) -> str:
    payload = {
        "provider": provider,
        "model": model,
        "prompt_version": prompt_version,
        "input_hash": hashlib.sha256(input_content.encode("utf-8", errors="ignore")).hexdigest(),
        "seller_profile_version": seller_profile_version,
        "config": config_dict or {},
    }
    raw = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def get_cached_output(db: Session, cache_key: str) -> dict | None:
    entry = db.query(ResearchCache).filter(ResearchCache.cache_key == cache_key).first()
    if not entry:
        return None
    if entry.expires_at:
        exp = entry.expires_at if entry.expires_at.tzinfo else entry.expires_at.replace(tzinfo=timezone.utc)
        if exp < datetime.now(timezone.utc):
            return None
    return entry.payload


def set_cached_output(db: Session, cache_key: str, cache_type: str, payload: dict, ttl_hours: int = 24) -> None:
    expires = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)
    existing = db.query(ResearchCache).filter(ResearchCache.cache_key == cache_key).first()
    if existing:
        existing.payload = payload
        existing.expires_at = expires
    else:
        db.add(ResearchCache(cache_key=cache_key, cache_type=cache_type, payload=payload, expires_at=expires))
    db.commit()
