from app.core.llm import ask_json
from app.schemas.classifier import ClassificationResult

result = ask_json(
    system_prompt="You classify scanned insurance documents.",
    user_text="What type of document is this?",
    schema=ClassificationResult,
    image_path="dataset/prescriptions/rx_PT_71993.png",
)
print(result)