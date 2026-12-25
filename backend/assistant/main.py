"""Saha Asistanı'nın web sunucusu."""

import logging
import os
from contextlib import asynccontextmanager
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, HTTPException, Query, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from google import genai
from pydantic import BaseModel, StringConstraints, model_validator

from .answer import Answer, PastFix, Review, Source, Step, ask, create_client
from .auth import log_in, require_login
from .conversation import Turn, understand
from .info import explain
from .manual import load_pages, render_page
from .review import review_step
from .store import Store

ROOT = Path(__file__).parents[2]
MANUAL_PATH = ROOT / "belgeler" / "carver-12-25-ton.pdf"
MANUAL_TITLE = "Carver kılavuzu"
SCREEN = ROOT / "web" / "dist"

load_dotenv(ROOT / "backend" / ".env")
logger = logging.getLogger("uvicorn.error")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")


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
    previous_id: UUID | None = None  # Aynı konuşmadaki önceki soru


class NewRecord(BaseModel):
    """İşe yarayan adım. Hepsi boşsa yarım kayıttır, o da kabul edilir."""

    check_index: int | None = None
    past_fix_index: int | None = None
    own_step: Text | None = None

    @model_validator(mode="after")
    def only_one_step(self):
        if sum(value is not None for value in self.__dict__.values()) > 1:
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


class ReviewOut(BaseModel):
    """Usta kaydının kılavuzla ilişkisi ve kılavuzun o konuda ne dediği."""

    relation: Literal["supports", "absent", "conflicts", "unsafe", "unchecked"]
    manual: StepOut | None


class PastFixOut(StepOut, ReviewOut):
    id: UUID
    count: int


class AnswerOut(BaseModel):
    question_id: UUID | None = None  # Soru sormayan mesajda boştur
    intent: Literal["fault", "job", "info", "other"]
    found: bool
    info: list[StepOut]
    incomplete: bool  # info adımlarından biri kılavuzda doğrulanamadı
    safety: list[StepOut]
    past_fixes: list[PastFixOut]
    warnings: list[PastFixOut]
    unsolved_count: int
    checks: list[StepOut]
    nearest: list[StepOut]


class OpenQuestion(BaseModel):
    question_id: UUID
    text: str
    count: int


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pages = load_pages(MANUAL_PATH, MANUAL_TITLE)
    app.state.store = Store(os.environ.get("DATABASE_URL", "postgresql:///saha_asistani"))
    app.state.store.open()
    yield
    app.state.store.close()


app = FastAPI(title="Saha Asistanı", lifespan=lifespan)
api = APIRouter(prefix="/api", dependencies=[Depends(require_login)])


@lru_cache
def get_client() -> genai.Client:
    if not os.environ.get("GEMINI_API_KEY"):
        raise HTTPException(503, "Sunucuda Gemini anahtarı tanımlı değil.")
    return create_client()


def get_machine(machine_id: str) -> Machine:
    if machine_id not in MACHINES:
        raise HTTPException(404, "Bu QR koda ait makine bulunamadı.")
    return MACHINES[machine_id]


def step_out(step: Step) -> StepOut:
    return StepOut(
        text=step.text,
        sources=[SourceOut(label=s.label, page=s.page, quote=s.quote) for s in step.sources],
    )


def past_fix_out(fix: PastFix) -> PastFixOut:
    manual = fix.review and fix.review.manual
    return PastFixOut(
        id=fix.id,
        count=fix.count,
        relation=fix.relation,
        manual=manual and step_out(manual),
        **step_out(fix.step).model_dump(),
    )


def load_step(row: dict) -> Step:
    return Step(row["text"], tuple(Source(**source) for source in row["sources"]))


def load_review(row: dict) -> Review:
    return Review(row["relation"], row["manual"] and load_step(row["manual"]))


def compare(client: genai.Client, fix_id: UUID, fault: str, step: str) -> Review:
    """Ustanın yazdığı adımı kılavuzla karşılaştırır ve sonucu saklar."""
    review, _ = review_step(client, MODEL, app.state.pages, fault, step)
    app.state.store.set_review(fix_id, asdict(review))
    return review


def compare_later(client: genai.Client, fix: PastFix) -> None:
    try:
        compare(client, fix.id, " / ".join(fix.faults), fix.step.text)
    except Exception:
        logger.exception("Kayıt kılavuzla karşılaştırılamadı, sonraki soruda yeniden denenir")


def past_fixes(machine_id: str) -> list[PastFix]:
    return [
        PastFix(
            id=row["id"],
            faults=tuple(row["faults"]),
            step=row["step"] and load_step(row["step"]),
            count=row["count"],
            review=row["review"] and load_review(row["review"]),
        )
        for row in app.state.store.past_fixes(machine_id)
    ]


def load_turn(row: dict) -> Turn:
    parts = [row["answer"].get(name, []) for name in ("info", "past_fixes", "checks")]
    return Turn(row["text"], tuple(load_step(step) for part in parts for step in part))


@api.get("/machines/{machine_id}")
def read_machine(machine: Annotated[Machine, Depends(get_machine)]) -> Machine:
    return machine


@api.get("/machines/{machine_id}/open-questions")
def open_questions(machine: Annotated[Machine, Depends(get_machine)]) -> list[OpenQuestion]:
    return app.state.store.open_questions(machine.id)


@api.post("/machines/{machine_id}/questions")
def ask_question(
    question: Question,
    machine: Annotated[Machine, Depends(get_machine)],
    client: Annotated[genai.Client, Depends(get_client)],
    background: BackgroundTasks,
) -> AnswerOut:
    turns = []
    if question.previous_id:
        turns = list(map(load_turn, app.state.store.conversation(machine.id, question.previous_id)))
        if not turns:
            raise HTTPException(404, "Konuşma bulunamadı. Yeni sohbet başlat.")
    pages = app.state.pages
    try:
        message = understand(client, MODEL, question.text, turns)
        if message.intent == "other":
            answer = Answer()
        elif message.intent == "fault":
            history = past_fixes(machine.id)
            answer, _ = ask(client, MODEL, pages, message.question, history, message.tried)
        else:
            is_job = message.intent == "job"
            answer = explain(client, MODEL, pages, message.question, is_job, machine.model)
    except Exception as error:
        # Hata "bulamadım" gibi görünmemeli, teknisyen tekrar deneyebilmeli.
        logger.exception("Gemini cevap vermedi")
        raise HTTPException(502, "Şu an cevap alınamadı. Birazdan tekrar sor.") from error

    for step in answer.dropped:
        logger.warning("Kaynağı doğrulanamayan adım elendi: %s", step)
    for fix in answer.warnings:
        if fix.relation == "unchecked":
            background.add_task(compare_later, client, fix)
    result = AnswerOut(
        intent=message.intent,
        found=answer.found,
        info=[step_out(step) for step in answer.info],
        incomplete=answer.incomplete,
        # Yapılacak iş yoksa güvenlik adımı da gösterilmez.
        safety=[step_out(step) for step in answer.safety]
        if answer.found or answer.warnings
        else [],
        past_fixes=[past_fix_out(fix) for fix in answer.past_fixes],
        warnings=[past_fix_out(fix) for fix in answer.warnings],
        unsolved_count=answer.unsolved_count,
        checks=[step_out(step) for step in answer.checks],
        nearest=[step_out(step) for step in answer.nearest],
    )
    if message.intent == "other":
        return result  # "Merhaba" ustaya sorulacak bir soru değildir
    saved = result.model_dump(mode="json", exclude={"question_id"})
    result.question_id = app.state.store.add_question(
        machine.id, message.question, saved, question.previous_id
    )
    return result


def shown_step(steps: list[dict], index: int) -> dict:
    if not 0 <= index < len(steps):
        raise HTTPException(422, "Bu adım listede yok.")
    return steps[index]


@api.post("/questions/{question_id}/records", status_code=201)
def add_record(question_id: UUID, record: NewRecord) -> RecordOut:
    question = app.state.store.get_question(question_id)
    if question is None:
        raise HTTPException(404, "Kaydın ait olduğu soru bulunamadı.")
    step, fix_id = None, None
    if record.check_index is not None:
        step = shown_step(question["answer"]["checks"], record.check_index)
    elif record.past_fix_index is not None:
        shown = shown_step(question["answer"]["past_fixes"], record.past_fix_index)
        step, fix_id = {"text": shown["text"], "sources": shown["sources"]}, UUID(shown["id"])
    elif record.own_step:
        step = {"text": record.own_step, "sources": []}
    return RecordOut(id=app.state.store.add_record(question_id, step, fix_id))


@api.post("/records/{record_id}/review")
def review_record(
    record_id: UUID, client: Annotated[genai.Client, Depends(get_client)]
) -> ReviewOut:
    """Kayıt bittikten sonra çağrılır, uzun sürse de hata verse de kayıt durur."""
    record = app.state.store.get_record(record_id)
    if record is None:
        raise HTTPException(404, "Kayıt bulunamadı.")
    if not record["step"] or record["step"]["sources"]:
        raise HTTPException(422, "Bu kayıtta karşılaştırılacak bir usta adımı yok.")
    if record["review"]:
        review = load_review(record["review"])
    else:
        try:
            review = compare(client, record["fix_id"], record["fault"], record["step"]["text"])
        except Exception as error:
            logger.exception("Kayıt kılavuzla karşılaştırılamadı")
            raise HTTPException(502, "Şu an kılavuzla karşılaştıramadım.") from error
    return ReviewOut(relation=review.relation, manual=review.manual and step_out(review.manual))


@api.put("/records/{record_id}/note", status_code=204)
def set_note(record_id: UUID, note: Note) -> None:
    if not app.state.store.set_note(record_id, note.text or None):
        raise HTTPException(404, "Kayıt bulunamadı.")


@api.delete("/records/{record_id}", status_code=204)
def undo_record(record_id: UUID) -> None:
    if not app.state.store.delete_record(record_id):
        raise HTTPException(404, "Kayıt bulunamadı.")


@api.get("/manual/pages/{number}")
def read_manual_page(number: int, quote: Annotated[list[str], Query()] = []) -> Response:
    if number not in {page.number for page in app.state.pages}:
        raise HTTPException(404, "Kılavuzda böyle bir sayfa yok.")
    image = render_page(MANUAL_PATH, number, quote)
    return Response(image, media_type="image/png", headers={"Cache-Control": "max-age=86400"})


app.post("/api/login", status_code=204)(log_in)
app.include_router(api)
app.mount("/assets", StaticFiles(directory=SCREEN / "assets", check_dir=False))


@app.get("/{path:path}", include_in_schema=False)
def read_screen(path: str) -> FileResponse:
    """Ekranın adresleri (/m/pres-3/qr gibi) tarayıcıda çözülür, hepsine aynı dosya gider."""
    if path.startswith("api/"):
        raise HTTPException(404, "Böyle bir adres yok.")
    if not (SCREEN / "index.html").exists():
        raise HTTPException(503, "Ekran derlenmemiş. web klasöründe npm run build çalıştır.")
    return FileResponse(SCREEN / "index.html", headers={"Cache-Control": "no-cache"})
