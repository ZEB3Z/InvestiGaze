IS_STUB = True


def scrub_text(text: str) -> tuple[str, tuple[str, ...]]:
    """Pass through unchanged; actual personal-data scrubbing is not implemented."""
    return text, ("SIMULATED: PII scrubbing is not implemented; content is unredacted.",)
