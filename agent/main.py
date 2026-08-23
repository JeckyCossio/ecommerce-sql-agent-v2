import os
from typing import Any

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI

from agent.database_tool import query_database

DEFAULT_GEMINI_MODEL = "gemini-3.6-flash"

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

    if not os.getenv("GEMINI_API_KEY") and not os.getenv("GOOGLE_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY não foi definida no arquivo .env.")

    gemini_model_name = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    gemini_model = ChatGoogleGenerativeAI(
        model=gemini_model_name,
        max_retries=2,
        timeout=30,
    )

    return create_agent(
        model=gemini_model,
        tools=[query_database],
        system_prompt=AGENT_INSTRUCTIONS,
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
                config={"recursion_limit": 8},
            )
            print(f"Resposta: {extract_response_text(agent_result)}")
        except Exception as agent_error:
            error_message = str(agent_error).splitlines()[0]
            print(f"Não foi possível responder: {error_message}")


if __name__ == "__main__":
    main()
