import os
from types import SimpleNamespace

import psycopg
import pytest
from fastapi.testclient import TestClient

from assistant import auth
from assistant.main import app


@pytest.fixture(scope="module")
def database():
    url = os.environ.get("TEST_DATABASE_URL", "postgresql:///saha_asistani_test")
    try:
        with psycopg.connect(url, connect_timeout=3) as db:
            db.execute("drop table if exists records, questions, faults, documents")
    except psycopg.OperationalError:
        pytest.skip("Test veritabanına bağlanılamadı, README'ye bak")
    return url


@pytest.fixture
def api(database, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", database)
    monkeypatch.setenv("APP_PASSWORD", "deneme")
    monkeypatch.setattr(auth, "time", SimpleNamespace(sleep=lambda seconds: None))
    with TestClient(app) as client:
        assert client.post("/api/login", json={"password": " deneme "}).status_code == 204
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def clean(database):
    with psycopg.connect(database) as db:
        db.execute("truncate records, questions, faults")
