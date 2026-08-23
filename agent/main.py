import os
from typing import Any
from uuid import uuid4

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver

from agent.database_tool import query_database

AGENT_INSTRUCTIONS = """
Voce e um assistente de analise de um e-commerce brasileiro.
Responda sempre em portugues, de forma curta e objetiva.

O banco PostgreSQL possui estas tabelas:
- customers: customer_id, name, email, city, state, created_at;
- categories: category_id, name;
- products: product_id, category_id, name, price, stock_quantity, active;
- orders: order_id, customer_id, order_date, status, total_amount;
- order_items: order_item_id, order_id, product_id, quantity, unit_price;
- payments: payment_id, order_id, payment_method, payment_status, paid_at;
- shipments: shipment_id, order_id, carrier_name,
  estimated_delivery_date, delivered_at;
- returns: return_id, order_id, reason, return_date, status.

Relacionamentos principais:
- customers 1:N orders;
- categories 1:N products;
- orders 1:N order_items e products 1:N order_items;
- orders 1:1 payments, shipments e returns.

Regras:
1. Use a ferramenta query_database para toda pergunta sobre os dados.
2. Gere somente uma consulta SELECT ou WITH por chamada.
3. Nunca altere, exclua ou crie dados ou estruturas.
4. Considere faturamento como pedidos com payment_status = 'approved'.
5. Nao invente informacoes ausentes no resultado.
6. Quando nao houver dados, diga isso claramente.
7. Apresente valores monetarios em reais e explique percentuais brevemente.
""".strip()


def create_ecommerce_agent() -> Any:
    load_dotenv()

    chat_model_name = os.getenv("CHAT_MODEL", "").strip()
    if not chat_model_name:
        raise RuntimeError("CHAT_MODEL não foi definido no arquivo .env.")

    if ":" not in chat_model_name:
        raise RuntimeError("CHAT_MODEL deve usar o formato 'provedor:modelo'.")

    try:
        chat_model = init_chat_model(
            chat_model_name,
            max_retries=2,
            timeout=30,
        )
    except (ImportError, ValueError) as model_error:
        raise RuntimeError(
            f"Não foi possível configurar CHAT_MODEL: {model_error}"
        ) from model_error

    return create_agent(
        model=chat_model,
        tools=[query_database],
        system_prompt=AGENT_INSTRUCTIONS,
        checkpointer=InMemorySaver(),
        name="ecommerce_sql_agent",
    )


def extract_response_text(agent_result: dict[str, Any]) -> str:
    last_message = agent_result["messages"][-1]
    response_text = getattr(last_message, "text", None)

    if isinstance(response_text, str) and response_text:
        return response_text

    message_content = last_message.content
    if isinstance(message_content, str):
        return message_content

    if isinstance(message_content, list):
        text_parts = [
            content_block.get("text", "")
            for content_block in message_content
            if isinstance(content_block, dict) and content_block.get("type") == "text"
        ]
        return "".join(text_parts).strip()

    return str(message_content)


def main() -> None:
    try:
        ecommerce_agent = create_ecommerce_agent()
    except RuntimeError as configuration_error:
        print(f"Erro de configuração: {configuration_error}")
        return

    conversation_id = uuid4().hex
    print("Agente de e-commerce iniciado. Digite 'sair' para encerrar.")

    while True:
        user_question = input("\nPergunta: ").strip()

        if user_question.lower() in {"sair", "exit", "quit"}:
            print("Até logo!")
            break

        if not user_question:
            continue

        try:
            agent_result = ecommerce_agent.invoke(
                {"messages": [{"role": "user", "content": user_question}]},
                config={
                    "configurable": {"thread_id": conversation_id},
                    "recursion_limit": 8,
                },
            )
            print(f"Resposta: {extract_response_text(agent_result)}")
        except Exception as agent_error:
            error_message = str(agent_error).splitlines()[0]
            print(f"Não foi possível responder: {error_message}")


if __name__ == "__main__":
    main()
