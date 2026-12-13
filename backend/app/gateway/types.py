from dataclasses import dataclass


@dataclass(frozen=True)
class LanguageCheck:
    supported: bool | None
    language: str | None
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class ImageStepResult:
    image_bytes: bytes
    image_format: str
    warnings: tuple[str, ...]
