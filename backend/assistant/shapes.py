"""Telefona giden ve veritabanında saklanan ortak biçimler."""

from typing import Literal

from pydantic import BaseModel

from .answer import Step

Relation = Literal["supports", "absent", "conflicts", "unsafe", "unchecked"]


class SourceOut(BaseModel):
    label: str
    page: int | None
    quote: str
    document: str | None = None


class StepOut(BaseModel):
    text: str
    sources: list[SourceOut]


class ReviewOut(BaseModel):
    """Usta kaydının kılavuzla ilişkisi ve kılavuzun o konuda ne dediği."""

    relation: Relation
    manual: StepOut | None


def step_out(step: Step) -> StepOut:
    return StepOut(text=step.text, sources=[SourceOut(**vars(s)) for s in step.sources])
