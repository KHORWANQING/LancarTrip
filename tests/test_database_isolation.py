import pytest
from sqlalchemy import text

from app import create_app
from config import Config, TestingConfig, is_formal_database_uri
from models import db


def test_default_app_in_pytest_mode_uses_memory_database():
    app = create_app()
    assert app.config["TESTING"] is True
    assert not is_formal_database_uri(app.config["SQLALCHEMY_DATABASE_URI"])


def test_testing_config_rejects_formal_database_path():
    class UnsafeTestingConfig(Config):
        TESTING = True

    with pytest.raises(RuntimeError, match="production database/travel.db"):
        create_app(UnsafeTestingConfig)


def test_test_database_allows_schema_and_writes_only_in_memory():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        db.session.execute(text("CREATE TABLE isolation_probe (id INTEGER)"))
        db.session.execute(text("INSERT INTO isolation_probe (id) VALUES (1)"))
        db.session.execute(text("UPDATE isolation_probe SET id = 2"))
        db.session.execute(text("DELETE FROM isolation_probe"))
        db.session.commit()
        db.drop_all()
