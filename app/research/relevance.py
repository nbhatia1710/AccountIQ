def calculate_relevance(text: str, company_name: str, capabilities: list[str]) -> tuple[float, float]:
    """Return (company_relevance_0_100, product_relevance_0_100)."""
    lower = (text or "").lower()
    comp_tokens = [t for t in company_name.lower().split() if len(t) > 2]
    comp_hits = sum(lower.count(t) for t in comp_tokens)
    company_rel = min(100.0, 35.0 + comp_hits * 15.0) if comp_hits > 0 else 10.0

    cap_hits = 0
    for cap in capabilities:
        for tok in cap.lower().split():
            if len(tok) > 3 and tok in lower:
                cap_hits += 1
    product_rel = min(100.0, 20.0 + cap_hits * 12.0) if cap_hits > 0 else 15.0
    return round(company_rel, 1), round(product_rel, 1)
