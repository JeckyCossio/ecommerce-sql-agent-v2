from types import SimpleNamespace
from typing import Any

import pytest
from langgraph.checkpoint.memory import InMemorySaver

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
    assert isinstance(captured["agent_kwargs"]["checkpointer"], InMemorySaver)


def test_new_agent_instance_uses_an_isolated_memory_store(monkeypatch) -> None:
    memory_stores = []

    monkeypatch.setenv("CHAT_MODEL", "openai:test-model")
    monkeypatch.setattr(
        main_module, "init_chat_model", lambda *args, **kwargs: object()
    )
    monkeypatch.setattr(
        main_module,
        "create_agent",
        lambda **kwargs: memory_stores.append(kwargs["checkpointer"]) or object(),
    )

    main_module.create_ecommerce_agent()
    main_module.create_ecommerce_agent()

    assert all(
        isinstance(memory_store, InMemorySaver) for memory_store in memory_stores
    )
    assert memory_stores[0] is not memory_stores[1]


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


def test_terminal_reuses_one_thread_during_the_current_session(monkeypatch) -> None:
    invocations = []
    user_inputs = iter(
        [
            "Meu nome é Ana",
            "Qual é o meu nome?",
            "sair",
        ]
    )

    class FakeAgent:
        def invoke(self, inputs, config):
            invocations.append((inputs, config))
            return {"messages": [SimpleNamespace(text="Resposta", content="Resposta")]}

    monkeypatch.setattr(main_module, "create_ecommerce_agent", FakeAgent)
    monkeypatch.setattr(main_module, "uuid4", lambda: SimpleNamespace(hex="session-1"))
    monkeypatch.setattr("builtins.input", lambda prompt: next(user_inputs))

    main_module.main()

    assert [invocation[0]["messages"][0]["content"] for invocation in invocations] == [
        "Meu nome é Ana",
        "Qual é o meu nome?",
    ]
    assert [
        invocation[1]["configurable"]["thread_id"] for invocation in invocations
    ] == ["session-1", "session-1"]
