from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def test_health_check() -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_home_serves_prototype() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "YmiRa" in response.text


def test_chat_rejects_blank_content() -> None:
    response = client.post(
        "/api/chat",
        json={
            "messages": [{"role": "user", "content": "   "}],
            "language": "en",
            "style": "visual",
            "level": "school",
        },
    )
    assert response.status_code == 422


def test_chat_rejects_unsupported_language() -> None:
    response = client.post(
        "/api/chat",
        json={
            "messages": [{"role": "user", "content": "Explain fractions."}],
            "language": "not-a-language",
            "style": "visual",
            "level": "school",
        },
    )
    assert response.status_code == 422


def test_chat_requires_model_configuration(monkeypatch) -> None:
    monkeypatch.setattr(main, "MODEL_API_KEY", "")
    response = client.post(
        "/api/chat",
        json={
            "messages": [{"role": "user", "content": "Explain fractions."}],
            "language": "en",
            "style": "visual",
            "level": "school",
        },
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "The learning model is not configured."


def test_chat_prompt_uses_selected_learning_preferences() -> None:
    request = main.ChatRequest(
        messages=[main.ChatMessage(role="user", content="Explain fractions.")],
        language="ta",
        style="story",
        level="college",
    )
    messages = main.build_model_messages(request)
    prompt = messages[0]["content"]
    assert "Tamil" in prompt
    assert "a short story" in prompt
    assert "college level" in prompt
    assert messages[-1]["content"] == "Explain fractions."


def test_chat_returns_model_answer_and_forwards_private_prompt(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class ModelResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return {"choices": [{"message": {"content": "Fractions are parts of a whole."}}]}

    class ModelClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url: str, **kwargs):
            captured["url"] = url
            captured.update(kwargs)
            return ModelResponse()

    monkeypatch.setattr(main, "MODEL_API_KEY", "test-token")
    monkeypatch.setattr(main, "MODEL_NAME", "test-model")
    monkeypatch.setattr(main, "MODEL_BASE_URL", "http://model.test/v1")
    monkeypatch.setattr(main.httpx, "AsyncClient", lambda **kwargs: ModelClient())
    response = client.post(
        "/api/chat",
        json={
            "messages": [{"role": "user", "content": "Explain fractions."}],
            "language": "en",
            "style": "visual",
            "level": "school",
        },
    )

    assert response.status_code == 200
    assert response.json() == {"answer": "Fractions are parts of a whole."}
    assert captured["url"] == "http://model.test/v1/chat/completions"
    assert captured["headers"] == {"Authorization": "Bearer test-token"}
    assert captured["json"]["model"] == "test-model"
    assert captured["json"]["messages"][0]["role"] == "system"
