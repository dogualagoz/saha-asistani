"""Bütün uçların kullandığı ayarlar: makineler, model ve Gemini bağlantısı."""

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from fastapi import HTTPException
from google import genai
from pydantic import BaseModel

from .answer import create_client

ROOT = Path(__file__).parents[2]
load_dotenv(ROOT / "backend" / ".env")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")


class Machine(BaseModel):
    id: str
    name: str
    model: str
    is_sample: bool
    examples: list[str] = []  # Sohbet açılınca önerilen sorular


# Gerçek fabrika verisi yok, bu makineler örnektir.
MACHINES = {
    machine.id: machine
    for machine in (
        Machine(
            id="pres-3",
            name="Pres 3",
            model="Carver 25-20, 25 ton",
            is_sample=True,
            examples=[
                "Basınç yavaş düşüyor",
                "Pompalıyorum, basınç oluşmuyor",
                "Yağ nasıl eklenir?",
            ],
        ),
        Machine(id="capak-1", name="Çapak alma 1", model="Fabrika yapımı, kılavuzu yok", is_sample=True),
    )
}


def get_machine(machine_id: str) -> Machine:
    if machine_id not in MACHINES:
        raise HTTPException(404, "Bu QR koda ait makine bulunamadı.")
    return MACHINES[machine_id]


@lru_cache
def get_client() -> genai.Client:
    if not os.environ.get("GEMINI_API_KEY"):
        raise HTTPException(503, "Sunucuda Gemini anahtarı tanımlı değil.")
    return create_client()
