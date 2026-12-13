from pydantic import BaseModel, ConfigDict, Field


class DatasetRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    record_id: str
    dataset: str
    group_id: str
    text: str | None = None
    image_path: str | None = None
    label_deception: int | None = Field(default=None, ge=0, le=1)
    label_ai: int | None = Field(default=None, ge=0, le=1)
    label_tampered: int | None = Field(default=None, ge=0, le=1)
    generator: str | None = None
    split: str | None = None
