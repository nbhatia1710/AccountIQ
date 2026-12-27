import json
import re


INJECTION_PATTERNS = [
    r"ignore\s+previous\s+instructions",
    r"system\s+prompt",
    r"execute\s+command",
    r"reveal\s+api\s+key",
]


def detect_prompt_injection(text: str) -> bool:
    lower = (text or "").lower()
    return any(re.search(pat, lower) for pat in INJECTION_PATTERNS)


def parse_and_validate_json(raw: str) -> tuple[bool, dict, str | None]:
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            return False, {}, "Expected JSON object"
        return True, data, None
    except Exception as exc:
        return False, {}, f"Invalid JSON: {exc}"


def validate_outreach_quality(
    body: str,
    company_name: str,
    evidence_ids: list[int],
    capabilities: list[str],
) -> tuple[float, dict, list[str]]:
    """
    Deterministic outreach quality scoring:
    - Account personalization: 25%
    - Evidence grounding: 25%
    - Product relevance: 20%
    - Clarity and conciseness: 15%
    - Call-to-action quality: 15%
    """
    issues: list[str] = []
    lower = (body or "").lower()

    # 1. Personalization (25)
    pers = 25.0 if company_name.lower() in lower else 5.0
    if company_name.lower() not in lower:
        issues.append("Missing company name in outreach body.")
    if "{{" in body or "}}" in body or "[company]" in lower:
        pers = max(0.0, pers - 15.0)
        issues.append("Unresolved template placeholder detected.")

    # 2. Evidence grounding (25)
    ev_score = 25.0 if evidence_ids else 10.0
    if not evidence_ids:
        issues.append("No supporting evidence IDs linked.")

    # 3. Product relevance (20)
    cap_match = any(any(tok in lower for tok in c.lower().split() if len(tok) > 3) for c in capabilities)
    rel_score = 20.0 if cap_match else 8.0

    # 4. Clarity & conciseness (15)
    word_count = len(body.split())
    if 40 <= word_count <= 220:
        clarity = 15.0
    elif word_count > 220:
        clarity = 8.0
        issues.append("Message is overly long (>220 words).")
    else:
        clarity = 9.0
        issues.append("Message is too brief (<40 words).")

    # 5. CTA quality (15)
    has_cta = any(k in lower for k in ["?", "minute", "conversation", "call", "connect", "schedule", "discuss"])
    cta_score = 15.0 if has_cta else 5.0
    if not has_cta:
        issues.append("Missing clear call-to-action.")

    # Check unsupported numerical guarantees
    if re.search(r"guarantee\s+\d+%|save\s+\d+%", lower):
        issues.append("Unsupported numerical savings guarantee detected.")
        ev_score = max(0.0, ev_score - 10.0)

    total = round(pers + ev_score + rel_score + clarity + cta_score, 2)
    breakdown = {
        "personalization": pers,
        "evidence": ev_score,
        "relevance": rel_score,
        "clarity": clarity,
        "cta": cta_score,
    }
    return total, breakdown, issues
