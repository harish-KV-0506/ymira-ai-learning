import logging
import os
from pathlib import Path
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

logger = logging.getLogger("ymira.api")
MODEL_BASE_URL = os.getenv("MODEL_BASE_URL", "http://localhost:8001/v1").rstrip("/")
MODEL_API_KEY = os.getenv("MODEL_API_KEY", "")
MODEL_NAME = os.getenv("MODEL_NAME", "ymira-tutor")
WEB_DIR = Path(os.getenv("WEB_DIR", Path(__file__).parents[2] / "web"))

Language = Literal["en", "ta", "hi", "es", "id"]
Style = Literal["visual", "story", "real-life", "step-by-step"]

app = FastAPI(title="YmiRa learning API", version="0.1.0")
app.mount("/assets", StaticFiles(directory=WEB_DIR), name="assets")


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message content cannot be blank.")
        return value


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=12)
    language: Language
    style: Style
    level: Literal["school", "college"]

    @field_validator("messages")
    @classmethod
    def latest_message_must_be_from_student(
        cls, value: list[ChatMessage]
    ) -> list[ChatMessage]:
        if value[-1].role != "user":
            raise ValueError("The latest message must be from the student.")
        return value


class ChatResponse(BaseModel):
    answer: str


def build_model_messages(request: ChatRequest) -> list[dict[str, str]]:
    languages = {
        "en": "English",
        "ta": "Tamil",
        "hi": "Hindi",
        "es": "Spanish",
        "id": "Indonesian",
    }
    styles = {
        "visual": "visual examples",
        "story": "a short story",
        "real-life": "a real-life situation",
        "step-by-step": "clear steps",
    }
    system_message = (
        "You are YmiRa, a warm, patient learning companion. "
        f"Teach at a {request.level} level in {languages[request.language]}, "
        f"using {styles[request.style]}. Welcome repeated questions without "
        "judgment, explain mistakes kindly, and keep the answer concise "
        "(about 140 words or fewer). End with one small check-for-understanding "
        "question. Support teachers; do not claim to replace them. You are not "
        "a therapist or clinician: do not diagnose or prescribe treatment. Do "
        "not ask for a student's name, address, school, contact details, or "
        "other identifying information."
    )
    return [
        {"role": "system", "content": system_message},
        *[message.model_dump() for message in request.messages],
    ]


@app.get("/healthz")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
async def home() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    if not MODEL_API_KEY:
        raise HTTPException(
            status_code=503, detail="The learning model is not configured."
        )

    headers = {"Authorization": f"Bearer {MODEL_API_KEY}"}
    payload = {
        "model": MODEL_NAME,
        "messages": build_model_messages(request),
        "max_tokens": 220,
        "temperature": 0.5,
    }
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(120.0, connect=5.0)
        ) as client:
            response = await client.post(
                f"{MODEL_BASE_URL}/chat/completions",
                headers=headers,
                json=payload,
            )
        response.raise_for_status()
        data = response.json()
        answer = data["choices"][0]["message"]["content"].strip()
        if not answer:
            raise ValueError("The model returned an empty answer.")
        return ChatResponse(answer=answer)
    except httpx.TimeoutException as exc:
        logger.warning("Model request timed out.")
        raise HTTPException(
            status_code=504, detail="The learning model took too long to respond."
        ) from exc
    except httpx.RequestError as exc:
        logger.warning("Model service could not be reached.")
        raise HTTPException(
            status_code=503, detail="The learning model is temporarily unavailable."
        ) from exc
    except (httpx.HTTPStatusError, KeyError, IndexError, TypeError, ValueError) as exc:
        logger.warning("Model service returned an unusable response.")
        raise HTTPException(
            status_code=502, detail="The learning model returned an invalid response."
        ) from exc
