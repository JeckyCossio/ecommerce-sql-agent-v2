from data_generator.generate_data import generate_dataset, render_seed_sql


def test_default_dataset_has_expected_volume() -> None:
    dataset = generate_dataset(42)

    assert len(dataset["categories"]) == 5
    assert len(dataset["customers"]) == 200
    assert len(dataset["products"]) == 50
    assert len(dataset["orders"]) == 1_000
    assert 2_400 <= len(dataset["order_items"]) <= 2_600
    assert len(dataset["payments"]) == 1_000
    assert dataset["shipments"]
    assert dataset["returns"]


def test_same_seed_repeats_the_same_data() -> None:
    assert generate_dataset(42) == generate_dataset(42)


def test_another_seed_changes_the_data() -> None:
    first = generate_dataset(42)
    second = generate_dataset(123)

    assert first["customers"] != second["customers"]
    assert first["orders"] != second["orders"]


def test_rendered_seed_is_an_executable_transaction() -> None:
    sql_text = render_seed_sql(generate_dataset(42), 42)

    assert sql_text.startswith("-- Arquivo gerado")
    assert "-- Semente utilizada: 42" in sql_text
    assert "BEGIN;" in sql_text
    assert "INSERT INTO orders" in sql_text
    assert sql_text.endswith("COMMIT;\n")
