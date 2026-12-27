import re
from urllib.parse import urlparse
from sqlalchemy.orm import Session
from app.models.company import Company, CompanyAlias


LEGAL_SUFFIXES = (
    "private limited", "pvt ltd", "pvt. ltd.", "limited", "ltd.", "ltd",
    "inc.", "inc", "corporation", "corp.", "corp", "llc", "plc", "india",
)


def normalize_company_name(name: str) -> str:
    """Normalize company name for duplicate detection without merging distinct regional subsidiaries."""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", name.lower()).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def extract_domain(website: str | None) -> str | None:
    if not website:
        return None
    url = website.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    try:
        host = urlparse(url).hostname or ""
        return host.lower().removeprefix("www.") or None
    except Exception:
        return None


def find_duplicate_company(db: Session, company_name: str, website: str | None = None) -> Company | None:
    norm = normalize_company_name(company_name)
    domain = extract_domain(website)

    existing = db.query(Company).filter(Company.normalized_name == norm).first()
    if existing:
        return existing

    if domain:
        existing_domain = db.query(Company).filter(Company.domain == domain).first()
        if existing_domain:
            return existing_domain

    alias = db.query(CompanyAlias).filter(CompanyAlias.normalized_alias == norm).first()
    if alias:
        return alias.company

    return None
