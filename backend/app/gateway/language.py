from backend.app.gateway.types import LanguageCheck

IS_STUB = True


def detect_language(text: str | None) -> LanguageCheck:
    """Return unknown rather than pretending that language was detected."""
    return LanguageCheck(
        supported=None,
        language=None,
        warnings=("SIMULATED: language detection is not implemented; language is unverified.",),
    )
