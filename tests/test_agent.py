from types import SimpleNamespace
from typing import Any

import agent.main as main_module
from agent.database_tool import query_database


def test_create_agent_uses_env_model_and_one_tool(monkeypatch):
    captured: dict[str, Any] = {}

    def fake_model(**kwargs):
        captured["model_kwargs"] = kwargs
        return object()

    def fake_create_agent(**kwargs):
        captured["agent_kwargs"] = kwargs
        return "agent-created"

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-custom")
    monkeypatch.setattr(main_module, "ChatGoogleGenerativeAI", fake_model)
    monkeypatch.setattr(main_module, "create_agent", fake_create_agent)

    result = main_module.create_ecommerce_agent()

    assert result == "agent-created"
    assert captured["model_kwargs"]["model"] == "gemini-custom"
    assert captured["agent_kwargs"]["tools"] == [query_database]


def test_response_text_accepts_text_content() -> None:
    result = {"messages": [SimpleNamespace(text="Resposta pronta", content="")]}

    assert main_module.extract_response_text(result) == "Resposta pronta"
