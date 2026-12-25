"""Saha Asistanı'nın web sunucusu."""

import logging
import os
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Response
from google import genai
from pydantic import BaseModel, StringConstraints

from .answer import Step, ask
from .manual import load_pages, render_page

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


class Question(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)]


class SourceOut(BaseModel):
    label: str
    page: int | None
    quote: str


class StepOut(BaseModel):
    text: str
    sources: list[SourceOut]


class AnswerOut(BaseModel):
    found: bool
    safety: list[StepOut]
    checks: list[StepOut]
    nearest: list[StepOut]


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pages = load_pages(MANUAL_PATH, MANUAL_TITLE)
    yield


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
    return AnswerOut(
        found=answer.found,
        safety=steps_out(answer.safety) if answer.found else [],
        checks=steps_out(answer.checks),
        nearest=[] if answer.found else steps_out(answer.nearest),
    )


@app.get("/api/manual/pages/{number}")
def read_manual_page(number: int, quote: Annotated[list[str], Query()] = []) -> Response:
    if number not in {page.number for page in app.state.pages}:
        raise HTTPException(404, "Kılavuzda böyle bir sayfa yok.")
    image = render_page(MANUAL_PATH, number, quote)
    return Response(image, media_type="image/png", headers={"Cache-Control": "max-age=86400"})
