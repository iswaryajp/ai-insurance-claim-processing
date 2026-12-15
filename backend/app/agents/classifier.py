from app.core.llm import ask_json
from app.schemas.classifier import ClassificationResult
from app.schemas.common import DocType

CONFIDENCE_THRESHOLD = 0.6

SYSTEM_PROMPT = """You classify scanned documents for a health insurance company.

Choose exactly one doc_type:
- CLAIM_FORM: a billing claim form such as CMS-1500 or UB-04.
- ID_DOCUMENT: a driver's license, passport, state ID, insurance member card or Medicare card.
- DISCHARGE_SUMMARY: a hospital summary of an inpatient stay.
- PRESCRIPTION: a prescriber's order for medication.
- POLICY_AMENDMENT: a request to change an insurance policy.
- UNKNOWN: anything else, including non-medical documents and blank pages.

Rules:
- If a form has an ID card attached below it, classify by the main form.
- Set legible to false if most of the text cannot be read.
- Lower your confidence when the scan is blurry or the type is unclear.
- Keep reasoning to one short sentence.
- Leave routing_tags empty."""

ROUTING: dict[DocType, list[str]] = {
    DocType.ID_DOCUMENT: ["kyc"],
    DocType.CLAIM_FORM: ["claims", "policy", "fraud"],
    DocType.DISCHARGE_SUMMARY: ["claims", "fraud"],
    DocType.PRESCRIPTION: ["claims", "fraud"],
    DocType.POLICY_AMENDMENT: ["kyc"],
    DocType.UNKNOWN: ["human_review"],
}


def classify_document(image_path: str) -> ClassificationResult:
    result = ask_json(
        system_prompt=SYSTEM_PROMPT,
        user_text="Classify this document.",
        schema=ClassificationResult,
        image_path=image_path,
        max_tokens=200,
    )

    tags = list(ROUTING[result.doc_type])
    if result.confidence < CONFIDENCE_THRESHOLD or not result.legible:
        if "human_review" not in tags:
            tags.append("human_review")
    result.routing_tags = tags
    return result