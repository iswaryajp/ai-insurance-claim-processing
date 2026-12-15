import base64
import hashlib
import io
import json
from pathlib import Path
from typing import TypeVar

from openai import OpenAI
from PIL import Image
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings

T = TypeVar("T", bound=BaseModel)

MAX_IMAGE_SIDE = 1600
CACHE_DIR = Path(".cache/llm")


def image_to_data_url(path: str) -> str:
    img = Image.open(path).convert("RGB")
    img.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=85)
    encoded = base64.b64encode(buffer.getvalue()).decode()
    return f"data:image/jpeg;base64,{encoded}"


def ask_json(
    system_prompt: str,
    user_text: str,
    schema: type[T],
    image_path: str | None = None,
    retries: int = 1,
    max_tokens: int = 300,
) -> T:
    settings = get_settings()
    model = settings.vision_model if image_path else settings.text_model

    instructions = (
        f"{system_prompt}\n\n"
        "Reply with one JSON object only, matching this JSON schema:\n"
        f"{json.dumps(schema.model_json_schema(), separators=(',', ':'))}"
    )

    image_url = image_to_data_url(image_path) if image_path else ""

    # Same model + prompt + image => same fingerprint => reuse the saved answer.
    key = hashlib.sha256(
        "\n".join([model, instructions, user_text, image_url]).encode()
    ).hexdigest()
    cache_file = CACHE_DIR / f"{key}.json"
    if cache_file.exists():
        return schema.model_validate_json(cache_file.read_text(encoding="utf-8"))

    content: list[dict] = [{"type": "text", "text": user_text}]
    if image_path:
        content.append({"type": "image_url", "image_url": {"url": image_url}})

    # max_retries: wait and retry automatically when the provider rate-limits us.
    client = OpenAI(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        max_retries=5,
    )

    last_error: Exception | None = None
    for _ in range(retries + 1):
        response = client.chat.completions.create(
            model=model,
            temperature=0,
            max_completion_tokens=max_tokens,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": content},
            ],
        )
        usage = response.usage
        if usage:
            print(f"[llm] in={usage.prompt_tokens} out={usage.completion_tokens}")

        raw = response.choices[0].message.content or ""
        try:
            result = schema.model_validate_json(raw)
        except ValidationError as error:
            last_error = error
            continue

        # Only valid answers are saved.
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(raw, encoding="utf-8")
        return result

    raise ValueError(f"Model did not return valid {schema.__name__}: {last_error}")
