"""Saha Asistanı'nın web sunucusu."""

import logging
import os
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Annotated
from uuid import UUID

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Response
from google import genai
from pydantic import BaseModel, StringConstraints, model_validator

from .answer import Step, ask
from .manual import load_pages, render_page
from .store import Store

ROOT = Path(__file__).parents[2]
MANUAL_PATH = ROOT / "belgeler" / "carver-12-25-ton.pdf"
MANUAL_TITLE = "Carver kılavuzu"

load_dotenv(ROOT / "backend" / ".env")
logger = logging.getLogger("uvicorn.error")


class Machine(BaseModel):
    id: str
    name: str
    model: str
    is_sample: bool


# Gerçek fabrika verisi yok, bu makine örnektir.
MACHINES = {
    "pres-3": Machine(id="pres-3", name="Pres 3", model="Carver 25-20, 25 ton", is_sample=True)
}


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)]


class Question(BaseModel):
    text: Text


class NewRecord(BaseModel):
    """İşe yarayan adım. İkisi de boşsa yarım kayıttır, o da kabul edilir."""

    check_index: int | None = None
    own_step: Text | None = None

    @model_validator(mode="after")
    def only_one_step(self):
        if self.check_index is not None and self.own_step is not None:
            raise ValueError("Kayıtta tek adım olur.")
        return self


class RecordOut(BaseModel):
    id: UUID


class Note(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class SourceOut(BaseModel):
    label: str
    page: int | None
    quote: str


class StepOut(BaseModel):
    text: str
    sources: list[SourceOut]


class AnswerOut(BaseModel):
    question_id: UUID | None = None
    found: bool
    safety: list[StepOut]
    checks: list[StepOut]
    nearest: list[StepOut]


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pages = load_pages(MANUAL_PATH, MANUAL_TITLE)
    app.state.store = Store(os.environ.get("DATABASE_URL", "postgresql:///saha_asistani"))
    app.state.store.open()
    yield
    app.state.store.close()


app = FastAPI(title="Saha Asistanı", lifespan=lifespan)


@lru_cache
def get_client() -> genai.Client:
    if not os.environ.get("GEMINI_API_KEY"):
        raise HTTPException(503, "Sunucuda Gemini anahtarı tanımlı değil.")
    return genai.Client()


def get_machine(machine_id: str) -> Machine:
    if machine_id not in MACHINES:
        raise HTTPException(404, "Bu QR koda ait makine bulunamadı.")
    return MACHINES[machine_id]


def steps_out(steps: list[Step]) -> list[StepOut]:
    return [
        StepOut(
            text=step.text,
            sources=[SourceOut(label=s.label, page=s.page, quote=s.quote) for s in step.sources],
        )
        for step in steps
    ]


@app.get("/api/machines/{machine_id}")
def read_machine(machine: Annotated[Machine, Depends(get_machine)]) -> Machine:
    return machine


@app.post("/api/machines/{machine_id}/questions")
def ask_question(
    question: Question,
    machine: Annotated[Machine, Depends(get_machine)],
    client: Annotated[genai.Client, Depends(get_client)],
) -> AnswerOut:
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    try:
        answer, _ = ask(client, model, app.state.pages, question.text)
    except Exception as error:
        # Hata "bulamadım" gibi görünmemeli, teknisyen tekrar deneyebilmeli.
        logger.exception("Gemini cevap vermedi")
        raise HTTPException(502, "Şu an cevap alınamadı. Birazdan tekrar sor.") from error

    for step in answer.dropped:
        logger.warning("Kaynağı doğrulanamayan adım elendi: %s", step)
    result = AnswerOut(
        found=answer.found,
        safety=steps_out(answer.safety) if answer.found else [],
        checks=steps_out(answer.checks),
        nearest=[] if answer.found else steps_out(answer.nearest),
    )
    saved = result.model_dump(exclude={"question_id"})
    result.question_id = app.state.store.add_question(machine.id, question.text, saved)
    return result


@app.post("/api/questions/{question_id}/records", status_code=201)
def add_record(question_id: UUID, record: NewRecord) -> RecordOut:
    question = app.state.store.get_question(question_id)
    if question is None:
        raise HTTPException(404, "Kaydın ait olduğu soru bulunamadı.")
    checks = question["answer"]["checks"]
    if record.check_index is not None and not 0 <= record.check_index < len(checks):
        raise HTTPException(422, "Bu adım listede yok.")
    return RecordOut(
        id=app.state.store.add_record(question_id, record.check_index, record.own_step)
    )


@app.put("/api/records/{record_id}/note", status_code=204)
def set_note(record_id: UUID, note: Note) -> None:
    if not app.state.store.set_note(record_id, note.text or None):
        raise HTTPException(404, "Kayıt bulunamadı.")


@app.delete("/api/records/{record_id}", status_code=204)
def undo_record(record_id: UUID) -> None:
    if not app.state.store.delete_record(record_id):
        raise HTTPException(404, "Kayıt bulunamadı.")


@app.get("/api/manual/pages/{number}")
def read_manual_page(number: int, quote: Annotated[list[str], Query()] = []) -> Response:
    if number not in {page.number for page in app.state.pages}:
        raise HTTPException(404, "Kılavuzda böyle bir sayfa yok.")
    image = render_page(MANUAL_PATH, number, quote)
    return Response(image, media_type="image/png", headers={"Cache-Control": "max-age=86400"})
