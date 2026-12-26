"""Testlerin ortak parçaları: sahte Gemini ve kısa yardımcılar."""

import json
from types import SimpleNamespace

import psycopg

from assistant.common import get_client
from assistant.main import app

VALVE = {"page": 16, "quote": "Close release valve."}
BALL = {"page": 16, "quote": "c) Replace ball."}
INVENTED = {"page": 16, "quote": "Replace the heating element."}


class FakeGemini:
    def __init__(
        self,
        steps=(),
        error=None,
        same_fault=(),
        relation="absent",
        intent="fault",
        question="",
        tried=(),
        parts=(),
        known=(),
        faults=(),
        told=(),
    ):
        self.interactions = self
        steps = [{"work": "look", **step} for step in steps]
        review = {"relation": relation, "text": "Kılavuz valfi kapat diyor."}
        review["sources"] = [] if relation == "absent" else [VALVE]
        self.outputs = {
            "DraftMessage": {
                "intent": intent,
                "question": question,
                "tried": list(tried),
                "known": list(known),
            },
            "Draft": {"sections": [], "steps": steps, "same_fault": list(same_fault)},
            "InfoDraft": {"sections": [], "parts": list(parts)},
            "DraftReview": review,
            "DraftMap": {"sections": [], "faults": list(faults)},
            "Proof": {"problems": []},
            "DraftStory": {"faults": list(told)},
        }
        self.inputs = {}
        self.error = error

    def create(self, **request):
        if self.error:
            raise self.error
        kind = request["response_format"]["schema"]["title"]
        self.inputs[kind] = request["input"]
        output = json.dumps(self.outputs[kind])
        return SimpleNamespace(status="completed", output_text=output, usage=None)


def ask(api, gemini, machine="pres-3", text="Basınç yavaş düşüyor", previous_id=None):
    app.dependency_overrides[get_client] = lambda: gemini
    question = {"text": text, "previous_id": previous_id}
    return api.post(f"/api/machines/{machine}/questions", json=question)


def rows(database, table):
    with psycopg.connect(database, row_factory=psycopg.rows.dict_row) as db:
        return {row["id"]: row for row in db.execute(f"select * from {table}")}
