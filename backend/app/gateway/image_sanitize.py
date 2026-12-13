from backend.app.gateway.types import ImageStepResult

IS_STUB = True


def sanitize_image(image_bytes: bytes, image_format: str) -> ImageStepResult:
    """Pass image bytes through; EXIF stripping and orientation are not implemented."""
    return ImageStepResult(
        image_bytes=image_bytes,
        image_format=image_format,
        warnings=("SIMULATED: image sanitization and EXIF normalization are not implemented.",),
    )
