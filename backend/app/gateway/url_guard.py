IS_STUB = True


class URLFetchNotImplemented(RuntimeError):
    """Raised because URL retrieval is deliberately outside the foundation scope."""


def guard_url(url: str, consent_external_fetch: bool) -> str:
    """Validate consent and reject fetching until the retrieval implementation exists."""
    if not consent_external_fetch:
        raise PermissionError("External URL fetching requires explicit consent")
    raise URLFetchNotImplemented("URL fetching is not implemented in the foundation")
