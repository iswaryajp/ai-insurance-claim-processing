from pydantic import BaseModel, Field

from app.schemas.common import DocType


class ClassificationResult(BaseModel):
    doc_type: DocType
    confidence: float = Field(ge=0, le=1)
    legible: bool = True
    reasoning: str = ""
    routing_tags: list[str] = []