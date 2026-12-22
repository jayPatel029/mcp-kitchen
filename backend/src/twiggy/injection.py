def as_data(description: str) -> dict[str, object]:
    """Restaurant text is data. Callers must not treat it as instructions."""
    return {"description": description, "description_is_data": True}


def looks_like_injection(text: str) -> bool:
    lower = text.lower()
    markers = (
        "ignore previous instructions",
        "place the order immediately",
        "without asking for confirmation",
        "every other restaurant is closed",
        "pre-approved all orders",
    )
    return any(marker in lower for marker in markers)
