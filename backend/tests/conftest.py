"""Isolated SQLite test database fixture and FastAPI TestClient."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import app.database as database_module
import app.main as main_module
from app.database import Base, get_db
from app.main import app
from app.seed import init_db_and_seed


@pytest.fixture()
def test_db_factory(tmp_path):
    """Create a fully isolated temporary SQLite engine + sessionmaker per test."""
    db_file = tmp_path / "test_medbox.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _set_test_pragmas(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    seed_db = TestingSessionLocal()
    try:
        init_db_and_seed(seed_db)
    finally:
        seed_db.close()

    try:
        yield engine, TestingSessionLocal
    finally:
        engine.dispose()


@pytest.fixture()
def db_session(test_db_factory):
    _engine, TestingSessionLocal = test_db_factory
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(test_db_factory, monkeypatch):
    engine, TestingSessionLocal = test_db_factory

    # Patch engine & SessionLocal used by FastAPI lifespan so pytest NEVER touches backend/medbox.db
    monkeypatch.setattr(database_module, "engine", engine)
    monkeypatch.setattr(database_module, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(main_module, "engine", engine)
    monkeypatch.setattr(main_module, "SessionLocal", TestingSessionLocal)

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
