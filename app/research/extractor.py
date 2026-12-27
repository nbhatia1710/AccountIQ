import hashlib
import re
from bs4 import BeautifulSoup


def compute_content_hash(text: str) -> str:
    normalized = re.sub(r"\s+", " ", (text or "").strip().lower())
    return hashlib.sha256(normalized.encode("utf-8", errors="ignore")).hexdigest()


def extract_clean_text(html_or_text: str, max_length: int = 20000) -> tuple[str, str]:
    """Extract title and cleaned main text from HTML, stripping nav/script/style boilerplate."""
    soup = BeautifulSoup(html_or_text or "", "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else "Untitled Source"
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator=" ", strip=True)
    text = re.sub(r"\s+", " ", text).strip()
    return title[:390], text[:max_length]
