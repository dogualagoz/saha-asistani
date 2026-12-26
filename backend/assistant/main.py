"""Saha Asistanı'nın web sunucusu."""

import logging
import os
from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from google import genai
from pydantic import BaseModel, Field, StringConstraints, model_validator

from . import knowledge
from .answer import Answer, PastFix, Review, Source, Step, add_general_safety, add_history, ask
from .auth import log_in, require_login
from .common import MODEL, ROOT, Machine, get_client, get_machine
from .conversation import Message, Turn, exact, understand
from .faultmap import Diagnosis, Fault, ambiguous, diagnose, resolve
from .info import explain
from .library import Library
from .proofread import Row, proofread, sound
from .review import review_step
from .shapes import ReviewOut, StepOut, step_out
from .store import Store

SCREEN = ROOT / "web" / "dist"
logger = logging.getLogger("uvicorn.error")

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)]


class Question(BaseModel):
    text: Text
    previous_id: UUID | None = None  # Aynı konuşmadaki önceki soru


class NewRecord(BaseModel):
    """İşe yarayan adım. Hepsi boşsa yarım kayıttır, o da kabul edilir."""

    cause_index: int | None = None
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


class Duration(BaseModel):
    minutes: Annotated[int, Field(ge=1, le=100_000)] | None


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
    choices: list[str] = []  # Hangi arıza olduğu anlaşılmadı, teknisyen birini seçer
    diagnosis: Diagnosis | None = None  # Onaylı haritadan gelen, sırayla sorulacak nedenler


class OpenQuestion(BaseModel):
    question_id: UUID
    text: str
    count: int


class FaultSummary(BaseModel):
    text: str
    count: int
    average_minutes: int | None
    total_minutes: int | None
    timed: int  # Süresi yazılmış kayıt sayısı
    last_fix: str | None


class Summary(BaseModel):
    days: int
    faults: list[FaultSummary]
    open_questions: int


SUMMARY_DAYS = 30


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.store = Store(os.environ.get("DATABASE_URL", "postgresql:///saha_asistani"))
    app.state.store.open()
    app.state.library = Library(app.state.store)
    app.state.library.add_sample()
    yield
    app.state.store.close()


app = FastAPI(title="Saha Asistanı", lifespan=lifespan)
api = APIRouter(prefix="/api", dependencies=[Depends(require_login)])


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


def compare(client: genai.Client, machine_id: str, fix_id: UUID, fault: str, step: str) -> Review:
    """Ustanın yazdığı adımı makinenin belgeleriyle karşılaştırır ve sonucu saklar."""
    pages = app.state.library.pages(machine_id)
    review = review_step(client, MODEL, pages, fault, step)[0] if pages else Review("absent")
    app.state.store.set_review(fix_id, asdict(review))
    return review


def compare_later(client: genai.Client, machine_id: str, fix: PastFix) -> None:
    try:
        compare(client, machine_id, fix.id, " / ".join(fix.faults), fix.step.text)
    except Exception:
        logger.exception("Kayıt kılavuzla karşılaştırılamadı, sonraki soruda yeniden denenir")


def past_fixes(machine_id: str) -> list[PastFix]:
    return [
        PastFix(
            id=row["id"],
            faults=tuple(dict.fromkeys(row["faults"])),
            step=row["step"] and load_step(row["step"]),
            count=row["count"],
            review=row["review"] and load_review(row["review"]),
        )
        for row in app.state.store.past_fixes(machine_id)
    ]


def read_message(
    client: genai.Client,
    text: str,
    turns: list[Turn],
    faults: list[Fault],
    history: list[PastFix],
) -> Message:
    """Haritadaki cümlenin aynısı yazıldıysa veya seçildiyse modele gerek yoktur.

    Aynı arızayı başka sözle anlatmış olabilecek bir kayıt veya usta anlatımı varsa yine sorulur.
    Model cevap vermezse birebir uyan arızayla devam edilir.
    """
    symptoms = [(fault.symptom,) for fault in faults]
    known = symptoms + [fix.faults for fix in history]
    same = exact(text, known)
    documents = {faults[i].document for i in same if i < len(faults)}
    certain = Message("fault", text, known=same) if documents else None
    settled = [fault.document in documents - {None} for fault in faults]
    settled += [any(exact(words, symptoms) for words in fix.faults) for fix in history]
    if certain and all(done or i in same for i, done in enumerate(settled)):
        return certain
    try:
        return understand(client, MODEL, text, turns, known)
    except Exception:
        if not certain:
            raise
        logger.exception("Mesaj modele sorulamadı, birebir uyan arızayla devam edildi")
        return certain


def load_turn(row: dict) -> Turn:
    parts = [row["answer"].get(name, []) for name in ("info", "past_fixes", "checks")]
    diagnosis = row["answer"].get("diagnosis") or {"limit": None, "causes": []}
    parts += [[diagnosis["limit"]] if diagnosis["limit"] else [], diagnosis["causes"]]
    return Turn(row["text"], tuple(load_step(step) for part in parts for step in part))


def proofread_answer(client: genai.Client, answer: Answer) -> None:
    """Canlı cevabın adımlarını denetler. İstek yanıtsız kalırsa yalnızca kodun denetimi yapılır.

    En yakın bölüm denetlenmez: iş adımı değildir, denetim "kılavuz bunu anlatmıyor" sözünü siliyordu.
    """
    steps = [*answer.checks, *answer.safety[1:]]  # İlk güvenlik adımı hazır karttır
    rows = [Row({"text": step.text}, [s.quote for s in step.sources]) for step in steps]
    try:
        good = proofread(client, MODEL, rows, timeout=8.0)
    except Exception:
        logger.exception("Cevabın Türkçesi denetlenemedi")
        good = sound(rows)
    checked = {
        id(step): Step(row.fields["text"], step.sources)
        for step, row, ok in zip(steps, rows, good)
        if ok
    }
    for step, ok in zip(steps, good):
        if not ok:
            logger.warning("Türkçesi kaynağıyla uyuşmayan adım elendi: %s", step)
    answer.checks = [checked[id(step)] for step in answer.checks if id(step) in checked]
    answer.safety[1:] = [checked[id(step)] for step in answer.safety[1:] if id(step) in checked]


def from_map(
    faults: list[Fault], fixes: list[PastFix], tried: tuple[Step, ...]
) -> tuple[Answer, Diagnosis] | None:
    """Onaylı haritadaki arıza için kılavuz yeniden okunmaz, sorular hazırdır."""
    failed = {step.text for step in tried}
    answer = Answer()
    add_history(answer, [fix for fix in fixes if not fix.step or fix.step.text not in failed])
    diagnosis = diagnose(faults, answer.past_fixes, tried)
    if not diagnosis:
        return None
    answer.safety = [load_step(step.model_dump()) for fault in faults for step in fault.safety]
    add_general_safety(answer)
    return answer, diagnosis


@api.get("/machines/{machine_id}")
def read_machine(machine: Annotated[Machine, Depends(get_machine)]) -> Machine:
    if machine.examples:
        return machine
    faults = knowledge.load_faults(app.state.store, machine.id)
    symptoms = [fault.symptom for fault in faults if fault.approved]
    return machine.model_copy(update={"examples": symptoms[:3]})


@api.get("/machines/{machine_id}/summary")
def read_summary(machine: Annotated[Machine, Depends(get_machine)]) -> Summary:
    store = app.state.store
    return Summary(
        days=SUMMARY_DAYS,
        faults=store.summary(machine.id, SUMMARY_DAYS),
        open_questions=len(store.open_questions(machine.id)),
    )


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
    pages = app.state.library.pages(machine.id)
    faults = [f for f in knowledge.load_faults(app.state.store, machine.id) if f.approved]
    history = past_fixes(machine.id)
    diagnosis, choices = None, []
    try:
        message = read_message(client, question.text, turns, faults, history)
        matched = resolve(message.question, [faults[i] for i in message.known if i < len(faults)])
        fixes = [history[i - len(faults)] for i in message.known if i >= len(faults)]
        if message.intent == "other":
            answer = Answer()
        elif message.intent == "fault":
            if choices := ambiguous(matched):
                answer = Answer()
            elif mapped := from_map(matched, fixes, message.tried):
                answer, diagnosis = mapped
            else:
                answer, _ = ask(client, MODEL, pages, message.question, history, message.tried)
                proofread_answer(client, answer)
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
            background.add_task(compare_later, client, machine.id, fix)
    for fault in matched:
        if any(cause.relation == "unchecked" and cause.text for cause in fault.causes):
            store, library = app.state.store, app.state.library
            background.add_task(knowledge.compare_told, client, store, library, fault)
    found = answer.found or diagnosis is not None
    result = AnswerOut(
        intent=message.intent,
        found=found,
        info=[step_out(step) for step in answer.info],
        incomplete=answer.incomplete,
        # Yapılacak iş yoksa güvenlik adımı da gösterilmez.
        safety=[step_out(step) for step in answer.safety]
        if found or answer.warnings
        else [],
        past_fixes=[past_fix_out(fix) for fix in answer.past_fixes],
        warnings=[past_fix_out(fix) for fix in answer.warnings],
        unsolved_count=answer.unsolved_count,
        checks=[step_out(step) for step in answer.checks],
        nearest=[step_out(step) for step in answer.nearest],
        choices=choices,
        diagnosis=diagnosis,
    )
    if message.intent == "other" or choices:
        return result  # "Merhaba" ve "hangisi?" ustaya sorulacak bir soru değildir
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
    step, fix_id, review = None, None, None
    if record.cause_index is not None:
        causes = (question["answer"].get("diagnosis") or {}).get("causes", [])
        shown = shown_step(causes, record.cause_index)
        step = {"text": shown["text"], "sources": shown["sources"]}
        review = {"relation": shown["relation"], "manual": shown["manual"]}
    elif record.check_index is not None:
        step = shown_step(question["answer"]["checks"], record.check_index)
    elif record.past_fix_index is not None:
        shown = shown_step(question["answer"]["past_fixes"], record.past_fix_index)
        step, fix_id = {"text": shown["text"], "sources": shown["sources"]}, UUID(shown["id"])
    elif record.own_step:
        step = {"text": record.own_step, "sources": []}
    return RecordOut(id=app.state.store.add_record(question_id, step, fix_id, review))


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
            fix = (record["fix_id"], record["fault"], record["step"]["text"])
            review = compare(client, record["machine_id"], *fix)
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


@api.put("/records/{record_id}/minutes", status_code=204)
def set_minutes(record_id: UUID, duration: Duration) -> None:
    if not app.state.store.set_minutes(record_id, duration.minutes):
        raise HTTPException(404, "Kayıt bulunamadı.")


api.include_router(knowledge.router)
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
