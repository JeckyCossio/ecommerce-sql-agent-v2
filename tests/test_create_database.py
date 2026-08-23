from dotenv import dotenv_values

import scripts.create_database as create_database_module


def test_save_environment_preserves_model_provider_settings(
    monkeypatch,
    tmp_path,
) -> None:
    environment_file = tmp_path / ".env"
    environment_file.write_text(
        "CHAT_MODEL=openai:test-model\n"
        "OPENAI_API_KEY=test-key\n"
        "DATABASE_URL=old-reader-url\n"
        "DATABASE_ADMIN_URL=old-admin-url\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(create_database_module, "ENV_FILE", environment_file)

    create_database_module.save_environment_file("new-admin", "new-reader")

    saved_settings = dotenv_values(environment_file)
    expected_reader_url = create_database_module.build_database_url(
        create_database_module.READER_USERNAME,
        "new-reader",
        create_database_module.DATABASE_NAME,
    )
    expected_admin_url = create_database_module.build_database_url(
        create_database_module.ADMIN_USERNAME,
        "new-admin",
        create_database_module.DATABASE_NAME,
    )

    assert saved_settings["CHAT_MODEL"] == "openai:test-model"
    assert saved_settings["OPENAI_API_KEY"] == "test-key"
    assert saved_settings["DATABASE_URL"] == expected_reader_url
    assert saved_settings["DATABASE_ADMIN_URL"] == expected_admin_url
