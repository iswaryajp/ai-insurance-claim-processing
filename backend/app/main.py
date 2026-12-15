from fastapi import FastAPI

from app.core.config import get_settings

app = FastAPI(title="MediShield Document Intake")


@app.get("/health")
def health():
    settings = get_settings()
    return {
        "status": "ok",
        "vision_model": settings.vision_model,
        "text_model": settings.text_model,
    }