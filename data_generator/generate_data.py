import argparse
import random
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

from faker import Faker

PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = PROJECT_DIRECTORY / "database" / "seed.sql"
DEFAULT_SEED = 42

CATEGORY_PRODUCTS = {
    "Eletronicos": (
        "Smartphone Aurora",
        "Notebook Horizon",
        "Tablet Pulse",
        "Smart TV Vision 50",
        "Monitor Focus 24",
        "Camera Click Pro",
        "Caixa de Som Wave",
        "Fone Bluetooth AirBeat",
        "Smartwatch Move",
        "Console NextPlay",
    ),
    "Informatica": (
        "Teclado Mecanico Strike",
        "Mouse Sem Fio Flow",
        "Webcam Clear HD",
        "SSD Fast 1TB",
        "Memoria RAM 16GB",
        "Roteador Connect AX",
        "Impressora Office Ink",
        "Hub USB-C Link",
        "Cadeira Gamer Level",
        "Mochila para Notebook Urban",
    ),
    "Casa": (
        "Cafeteira Aroma",
        "Liquidificador Mix",
        "Panela Eletrica Sabor",
        "Aspirador Compact",
        "Ventilador Breeze",
        "Jogo de Panelas Chef",
        "Luminaria de Mesa Light",
        "Organizador Modular",
        "Jogo de Cama Confort",
        "Toalha de Banho Soft",
    ),
    "Esportes": (
        "Bicicleta Trail",
        "Tenis Runner",
        "Tapete de Yoga Balance",
        "Halter 10kg Power",
        "Bola de Futebol Pro",
        "Mochila Esportiva Active",
        "Garrafa Termica Sprint",
        "Corda de Pular Speed",
        "Kit Faixas Elasticas Flex",
        "Luva de Academia Grip",
    ),
    "Livros": (
        "Python na Pratica",
        "SQL para Analise de Dados",
        "Arquitetura de Software Simples",
        "Fundamentos de Algoritmos",
        "Introducao ao PostgreSQL",
        "APIs com Python",
        "Git sem Misterio",
        "Estatistica para Negocios",
        "Carreira em Tecnologia",
        "Logica de Programacao",
    ),
}

STATES = (
    "SP",
    "RJ",
    "MG",
    "PR",
    "SC",
    "RS",
    "BA",
    "PE",
    "GO",
    "DF",
)


def normalize_money(value: Decimal | float) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def generate_random_datetime(
    random_generator: random.Random,
    start: datetime,
    end: datetime,
) -> datetime:
    seconds = int((end - start).total_seconds())
    return start + timedelta(seconds=random_generator.randint(0, seconds))


def generate_dataset(seed: int = DEFAULT_SEED) -> dict[str, list[tuple[Any, ...]]]:
    random_generator = random.Random(seed)
    faker = Faker("pt_BR")
    faker.seed_instance(seed)

    categories = [(name,) for name in CATEGORY_PRODUCTS]

    products: list[tuple[Any, ...]] = []
    product_prices: dict[int, Decimal] = {}
    product_id = 1
    for category_id, product_names in enumerate(CATEGORY_PRODUCTS.values(), start=1):
        for product_name in product_names:
            if category_id == 5:
                price = normalize_money(random_generator.uniform(35, 140))
            elif category_id in (3, 4):
                price = normalize_money(random_generator.uniform(45, 900))
            else:
                price = normalize_money(random_generator.uniform(80, 5_500))
            product_prices[product_id] = price
            products.append(
                (
                    category_id,
                    product_name,
                    price,
                    random_generator.randint(15, 250),
                    random_generator.random() > 0.06,
                )
            )
            product_id += 1

    customer_start = datetime(2022, 1, 1, tzinfo=timezone.utc)
    customer_end = datetime(2023, 12, 31, 23, 59, tzinfo=timezone.utc)
    customers = []
    for customer_id in range(1, 201):
        customer_name = faker.name()
        email = f"cliente{customer_id:03d}@exemplo.com"
        customers.append(
            (
                customer_name,
                email,
                faker.city(),
                random_generator.choice(STATES),
                generate_random_datetime(
                    random_generator,
                    customer_start,
                    customer_end,
                ),
            )
        )

    order_start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    order_end = datetime(2025, 12, 31, 23, 59, tzinfo=timezone.utc)
    orders: list[tuple[Any, ...]] = []
    order_items: list[tuple[Any, ...]] = []
    payments: list[tuple[Any, ...]] = []
    shipments: list[tuple[Any, ...]] = []
    returns: list[tuple[Any, ...]] = []

    carriers = ("Correios", "Loggi", "Jadlog", "Total Express")
    return_reasons = (
        "Produto com defeito",
        "Tamanho ou modelo incorreto",
        "Arrependimento da compra",
        "Produto diferente do anunciado",
        "Avaria durante o transporte",
    )

    for order_id in range(1, 1_001):
        customer_id = random_generator.randint(1, 200)
        order_date = generate_random_datetime(
            random_generator,
            order_start,
            order_end,
        )
        status = random_generator.choices(
            ("pending", "paid", "shipped", "delivered", "cancelled"),
            weights=(7, 15, 18, 52, 8),
            k=1,
        )[0]

        selected_product_ids = random_generator.sample(
            range(1, 51),
            random_generator.randint(1, 4),
        )
        total_amount = Decimal(0)
        for selected_product_id in selected_product_ids:
            quantity = random_generator.choices(
                (1, 2, 3, 4),
                weights=(55, 28, 12, 5),
                k=1,
            )[0]
            discount = Decimal(str(random_generator.choice((0.85, 0.90, 0.95, 1.00))))
            unit_price = normalize_money(product_prices[selected_product_id] * discount)
            total_amount += unit_price * quantity
            order_items.append((order_id, selected_product_id, quantity, unit_price))

        total_amount = normalize_money(total_amount)
        orders.append((customer_id, order_date, status, total_amount))

        payment_method = random_generator.choice(
            ("credit_card", "debit_card", "pix", "boleto")
        )
        if status == "pending":
            payment_status = "pending"
            paid_at = None
        elif status == "cancelled":
            payment_status = random_generator.choice(("failed", "refunded"))
            paid_at = (
                order_date + timedelta(minutes=random_generator.randint(2, 240))
                if payment_status == "refunded"
                else None
            )
        else:
            payment_status = "approved"
            paid_at = order_date + timedelta(minutes=random_generator.randint(1, 180))
        payments.append((order_id, payment_method, payment_status, paid_at))

        if status in ("shipped", "delivered"):
            carrier_name = random_generator.choice(carriers)
            estimated_date = order_date.date() + timedelta(
                days=random_generator.randint(4, 12)
            )
            delivered_at = None
            if status == "delivered":
                delay_choices = {
                    "Correios": (-2, -1, 0, 0, 1, 2, 3, 5),
                    "Loggi": (-2, -1, -1, 0, 0, 0, 1, 2),
                    "Jadlog": (-1, 0, 0, 0, 1, 2, 3),
                    "Total Express": (-2, -1, 0, 0, 0, 1, 2),
                }
                delivered_date = estimated_date + timedelta(
                    days=random_generator.choice(delay_choices[carrier_name])
                )
                delivered_at = datetime.combine(
                    delivered_date,
                    datetime.min.time(),
                    tzinfo=timezone.utc,
                ) + timedelta(
                    hours=random_generator.randint(8, 20),
                    minutes=random_generator.randint(0, 59),
                )
            shipments.append((order_id, carrier_name, estimated_date, delivered_at))

            if delivered_at is not None and random_generator.random() < 0.12:
                returns.append(
                    (
                        order_id,
                        random_generator.choice(return_reasons),
                        delivered_at.date()
                        + timedelta(days=random_generator.randint(1, 20)),
                        random_generator.choices(
                            ("requested", "approved", "received", "rejected"),
                            weights=(15, 30, 45, 10),
                            k=1,
                        )[0],
                    )
                )

    return {
        "categories": categories,
        "customers": customers,
        "products": products,
        "orders": orders,
        "order_items": order_items,
        "payments": payments,
        "shipments": shipments,
        "returns": returns,
    }


def render_sql_value(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, Decimal)):
        return str(value)
    if isinstance(value, (date, datetime)):
        return "'" + value.isoformat() + "'"
    escaped = str(value).replace("'", "''")
    return f"'{escaped}'"


def render_insert_statement(
    table_name: str,
    column_names: tuple[str, ...],
    rows: list[tuple[Any, ...]],
) -> str:
    rendered_rows = [
        "    (" + ", ".join(render_sql_value(value) for value in row) + ")"
        for row in rows
    ]
    return (
        f"INSERT INTO {table_name} ({', '.join(column_names)}) VALUES\n"
        + ",\n".join(rendered_rows)
        + ";\n"
    )


def render_seed_sql(dataset: dict[str, list[tuple[Any, ...]]], seed: int) -> str:
    table_definitions = (
        ("categories", ("name",)),
        ("customers", ("name", "email", "city", "state", "created_at")),
        (
            "products",
            ("category_id", "name", "price", "stock_quantity", "active"),
        ),
        ("orders", ("customer_id", "order_date", "status", "total_amount")),
        ("order_items", ("order_id", "product_id", "quantity", "unit_price")),
        (
            "payments",
            ("order_id", "payment_method", "payment_status", "paid_at"),
        ),
        (
            "shipments",
            (
                "order_id",
                "carrier_name",
                "estimated_delivery_date",
                "delivered_at",
            ),
        ),
        ("returns", ("order_id", "reason", "return_date", "status")),
    )

    sql_parts = [
        "-- Arquivo gerado com dados fictícios para demonstração.\n",
        f"-- Semente utilizada: {seed}\n\n",
        "BEGIN;\n",
        (
            "TRUNCATE TABLE returns, shipments, payments, order_items, orders, "
            "products, categories, customers RESTART IDENTITY CASCADE;\n\n"
        ),
    ]
    for table_name, column_names in table_definitions:
        sql_parts.append(
            render_insert_statement(
                table_name,
                column_names,
                dataset[table_name],
            )
        )
        sql_parts.append("\n")
    sql_parts.append("COMMIT;\n")
    return "".join(sql_parts)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera o arquivo SQL com dados ficticios do e-commerce."
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help=f"Semente dos sorteios (padrao: {DEFAULT_SEED}).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Caminho do arquivo SQL de saida.",
    )
    return parser.parse_args()


def main() -> None:
    arguments = parse_args()
    dataset = generate_dataset(arguments.seed)
    sql_text = render_seed_sql(dataset, arguments.seed)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(sql_text, encoding="utf-8")

    row_counts = ", ".join(
        f"{table_name}={len(rows)}" for table_name, rows in dataset.items()
    )
    print(f"Dados gerados em {arguments.output}")
    print(row_counts)


if __name__ == "__main__":
    main()
