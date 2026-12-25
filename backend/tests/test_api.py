import json
from types import SimpleNamespace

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


@pytest.fixture
def api():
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

    assert response.json() == {"found": False, "safety": [], "checks": [], "nearest": []}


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
