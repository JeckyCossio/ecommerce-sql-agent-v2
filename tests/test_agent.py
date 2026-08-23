from types import SimpleNamespace
from typing import Any

import pytest

import agent.main as main_module
from agent.database_tool import query_database


@pytest.mark.parametrize(
    "chat_model_name",
    [
        "openai:test-model",
        "anthropic:test-model",
        "google_genai:test-model",
        "ollama:test-model",
    ],
)
def test_create_agent_uses_configured_provider_and_one_tool(
    monkeypatch,
    chat_model_name: str,
):
    captured: dict[str, Any] = {}

    def fake_model(model: str, **kwargs):
        captured["model"] = model
        captured["model_kwargs"] = kwargs
        return object()

    def fake_create_agent(**kwargs):
        captured["agent_kwargs"] = kwargs
        return "agent-created"

    monkeypatch.setenv("CHAT_MODEL", chat_model_name)
    monkeypatch.setattr(main_module, "init_chat_model", fake_model)
    monkeypatch.setattr(main_module, "create_agent", fake_create_agent)

    result = main_module.create_ecommerce_agent()

    assert result == "agent-created"
    assert captured["model"] == chat_model_name
    assert captured["model_kwargs"] == {"max_retries": 2, "timeout": 30}
    assert captured["agent_kwargs"]["tools"] == [query_database]


def test_create_agent_requires_provider_and_model(monkeypatch) -> None:
    monkeypatch.delenv("CHAT_MODEL", raising=False)

    with pytest.raises(RuntimeError, match="CHAT_MODEL não foi definido"):
        main_module.create_ecommerce_agent()


def test_create_agent_rejects_model_without_provider(monkeypatch) -> None:
    monkeypatch.setenv("CHAT_MODEL", "model-without-provider")

    with pytest.raises(RuntimeError, match="provedor:modelo"):
        main_module.create_ecommerce_agent()


def test_response_text_accepts_text_content() -> None:
    result = {"messages": [SimpleNamespace(text="Resposta pronta", content="")]}

    assert main_module.extract_response_text(result) == "Resposta pronta"
