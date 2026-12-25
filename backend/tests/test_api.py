import json
import os
from types import SimpleNamespace
from uuid import UUID, uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from assistant.main import MANUAL_PATH, app, get_client

pytestmark = pytest.mark.skipif(
    not MANUAL_PATH.exists(), reason="Kılavuz PDF'i indirilmemiş, README'ye bak"
)

VALVE = {"page": 16, "quote": "Close release valve."}
INVENTED = {"page": 16, "quote": "Replace the heating element."}


class FakeGemini:
    def __init__(self, steps=None, error=None):
        self.interactions = self
        self.steps, self.error = steps, error

    def create(self, **request):
        if self.error:
            raise self.error
        return SimpleNamespace(
            status="completed", output_text=json.dumps({"steps": self.steps}), usage=None
        )


@pytest.fixture(scope="module")
def database():
    url = os.environ.get("TEST_DATABASE_URL", "postgresql:///saha_asistani_test")
    try:
        with psycopg.connect(url, connect_timeout=3) as db:
            db.execute("drop table if exists records, questions")
    except psycopg.OperationalError:
        pytest.skip("Test veritabanına bağlanılamadı, README'ye bak")
    return url


@pytest.fixture
def api(database, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", database)
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def ask(api, gemini, machine="pres-3", text="Basınç yavaş düşüyor"):
    app.dependency_overrides[get_client] = lambda: gemini
    return api.post(f"/api/machines/{machine}/questions", json={"text": text})


def test_answer_has_safety_and_sourced_checks(api):
    step = {"kind": "check", "text": "Tahliye valfini kapat.", "sources": [VALVE]}
    answer = ask(api, FakeGemini([step])).json()

    assert answer["found"]
    assert answer["safety"][0]["sources"][0]["label"] == "genel bilgi"
    assert answer["checks"][0]["sources"][0]["page"] == 16


def test_invented_step_never_reaches_the_phone(api):
    step = {"kind": "check", "text": "Rezistansı değiştir.", "sources": [INVENTED]}
    response = ask(api, FakeGemini([step]))

    answer = response.json()
    assert not answer["found"]
    assert answer["safety"] == answer["checks"] == answer["nearest"] == []


def test_model_failure_is_not_reported_as_not_found(api):
    assert ask(api, FakeGemini(error=TimeoutError())).status_code == 502


def test_unknown_machine(api):
    assert api.get("/api/machines/yok").status_code == 404
    assert ask(api, FakeGemini([]), machine="yok").status_code == 404


def test_blank_question_is_rejected(api):
    assert ask(api, FakeGemini([]), text="   ").status_code == 422


def test_sample_machine_is_marked(api):
    assert api.get("/api/machines/pres-3").json()["is_sample"] is True


def test_manual_page_is_an_image_and_quote_changes_it(api):
    plain = api.get("/api/manual/pages/16")
    marked = api.get("/api/manual/pages/16", params={"quote": VALVE["quote"]})

    both = api.get("/api/manual/pages/16", params={"quote": [VALVE["quote"], "Replace ram seal"]})

    assert plain.headers["content-type"] == "image/png"
    assert len({plain.content, marked.content, both.content}) == 3
    assert api.get("/api/manual/pages/99").status_code == 404


def rows(database, table):
    with psycopg.connect(database, row_factory=psycopg.rows.dict_row) as db:
        return {row["id"]: row for row in db.execute(f"select * from {table}")}


@pytest.fixture
def question_id(api):
    step = {"kind": "check", "text": "Tahliye valfini kapat.", "sources": [VALVE]}
    return ask(api, FakeGemini([step])).json()["question_id"]


def save(api, question_id, **record):
    return api.post(f"/api/questions/{question_id}/records", json=record)


def test_question_is_stored_with_its_answer(api, database, question_id):
    question = rows(database, "questions")[UUID(question_id)]

    assert question["text"] == "Basınç yavaş düşüyor"
    assert question["answer"]["checks"][0]["text"] == "Tahliye valfini kapat."


def test_one_tap_record_can_be_undone(api, database, question_id):
    response = save(api, question_id, check_index=0)
    record_id = response.json()["id"]

    assert response.status_code == 201
    assert rows(database, "records")[UUID(record_id)]["check_index"] == 0
    assert api.delete(f"/api/records/{record_id}").status_code == 204
    assert UUID(record_id) not in rows(database, "records")
    assert api.delete(f"/api/records/{record_id}").status_code == 404


def test_own_step_and_half_record_are_accepted(api, database, question_id):
    own = save(api, question_id, own_step="Hortum kelepçesini sıktım").json()["id"]
    half = save(api, question_id).json()["id"]
    records = rows(database, "records")

    assert records[UUID(own)]["own_step"] == "Hortum kelepçesini sıktım"
    assert records[UUID(half)]["check_index"] is None
    assert records[UUID(half)]["own_step"] is None


def test_record_must_point_to_a_shown_step(api, question_id):
    assert save(api, question_id, check_index=1).status_code == 422
    assert save(api, question_id, check_index=-1).status_code == 422
    assert save(api, question_id, check_index=0, own_step="Başka adım").status_code == 422
    assert save(api, uuid4(), check_index=0).status_code == 404


def test_note_is_optional_and_can_be_cleared(api, database, question_id):
    record_id = save(api, question_id, check_index=0).json()["id"]
    url = f"/api/records/{record_id}/note"

    assert rows(database, "records")[UUID(record_id)]["note"] is None
    assert api.put(url, json={"text": "Conta da eskimiş"}).status_code == 204
    assert rows(database, "records")[UUID(record_id)]["note"] == "Conta da eskimiş"
    api.put(url, json={"text": " "})
    assert rows(database, "records")[UUID(record_id)]["note"] is None
