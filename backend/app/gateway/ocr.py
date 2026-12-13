IS_STUB = True


def extract_text(image_bytes: bytes, image_format: str) -> tuple[str | None, tuple[str, ...]]:
    """OCR stub: deliberately returns no extracted text."""
    del image_bytes, image_format
    return None, ("SIMULATED: OCR is not implemented; no text was extracted from the image.",)
