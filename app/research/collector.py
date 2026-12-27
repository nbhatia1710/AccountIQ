import httpx
from app.config import settings
from app.utils.security import is_safe_public_url


async def fetch_public_url(url: str, max_bytes: int = 1_500_000) -> tuple[bool, str, str]:
    """
    Safely fetch a public HTTP/HTTPS URL with SSRF protection, redirect revalidation,
    timeout, and response size limit.
    Returns (success, final_url_or_error, content).
    """
    safe, reason = is_safe_public_url(url)
    if not safe:
        return False, f"Blocked URL: {reason}", ""

    try:
        async with httpx.AsyncClient(
            timeout=settings.RESEARCH_TIMEOUT_SECONDS,
            follow_redirects=False,
            headers={"User-Agent": "AccountIQ-ResearchBot/1.0"},
        ) as client:
            current_url = url
            for _ in range(3):
                resp = await client.get(current_url)
                if resp.status_code in (301, 302, 303, 307, 308):
                    loc = resp.headers.get("location")
                    if not loc:
                        return False, "Redirect missing location", ""
                    safe_redir, redir_reason = is_safe_public_url(loc)
                    if not safe_redir:
                        return False, f"Blocked redirect: {redir_reason}", ""
                    current_url = loc
                    continue
                resp.raise_for_status()
                raw = resp.content[:max_bytes]
                return True, current_url, raw.decode("utf-8", errors="ignore")
            return False, "Too many redirects", ""
    except Exception as exc:
        return False, str(exc), ""
