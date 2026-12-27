from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus
import feedparser
import httpx
from app.config import settings
from app.utils.security import is_safe_public_url


async def fetch_company_rss_news(company_name: str, max_items: int = 5) -> list[dict]:
    """Fetch recent public news items for a company via Google News RSS."""
    query = quote_plus(f'"{company_name}" (supply chain OR manufacturing OR distribution OR expansion)')
    rss_url = f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"

    safe, _ = is_safe_public_url(rss_url)
    if not safe:
        return []

    try:
        async with httpx.AsyncClient(timeout=settings.RESEARCH_TIMEOUT_SECONDS, follow_redirects=True) as client:
            resp = await client.get(rss_url, headers={"User-Agent": "AccountIQ-ResearchBot/1.0"})
            resp.raise_for_status()
            feed = feedparser.parse(resp.text)
    except Exception:
        return []

    items = []
    for entry in feed.entries[:max_items]:
        pub_dt = None
        if getattr(entry, "published", None):
            try:
                pub_dt = parsedate_to_datetime(entry.published)
                if pub_dt.tzinfo is None:
                    pub_dt = pub_dt.replace(tzinfo=timezone.utc)
            except Exception:
                pub_dt = None

        source_obj = getattr(entry, "source", None)
        publisher = source_obj.get("title") if isinstance(source_obj, dict) else "Public News RSS"
        items.append({
            "title": getattr(entry, "title", "News Item")[:390],
            "publisher": publisher,
            "url": getattr(entry, "link", ""),
            "published_dt": pub_dt or datetime.now(timezone.utc),
            "summary": getattr(entry, "summary", "")[:2000],
        })
    return items
