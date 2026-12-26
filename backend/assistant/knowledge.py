"""Belgeler, arıza haritası ve ustanın anlattıkları."""

import logging
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Body, Depends, HTTPException, Query, Request, Response
from google import genai
from pydantic import BaseModel, StringConstraints

from .common import MODEL, Machine, get_client, get_machine
from .faultmap import STORY_LABEL, Fault, extract_map, extract_story
from .library import BadDocument, Library
from .review import review_step
from .shapes import SourceOut, step_out
from .store import Store

logger = logging.getLogger("uvicorn.error")
router = APIRouter()

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class DocumentOut(BaseModel):
    """status: new okunmadı, reading okunuyor, ready haritası hazır, failed okunamadı."""

    id: UUID
    title: str
    page_count: int
    status: Literal["new", "reading", "ready", "failed"]


class Story(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=2000)]


class Approval(BaseModel):
    """Ustanın anlatırken söylemediği çözümler, nedenin sırasına göre."""

    fixes: dict[int, Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]] = {}


def get_store(request: Request) -> Store:
    return request.app.state.store


def get_library(request: Request) -> Library:
    return request.app.state.library


StoreDep = Annotated[Store, Depends(get_store)]
LibraryDep = Annotated[Library, Depends(get_library)]
MachineDep = Annotated[Machine, Depends(get_machine)]
ClientDep = Annotated[genai.Client, Depends(get_client)]


def load_faults(store: Store, machine_id: str) -> list[Fault]:
    return [Fault(**row, **row.pop("body")) for row in store.faults(machine_id)]


def read_map(client: genai.Client, library: Library, document_id: UUID, title: str) -> None:
    """Yaklaşık yarım dakika sürer, arka planda çalışır."""
    try:
        pages = library.document_pages(document_id, title)
        faults, dropped, _ = extract_map(client, MODEL, pages)
        for item in dropped:
            logger.warning("Kaynağı doğrulanamayan parça haritaya girmedi: %s", item)
        bodies = [(symptom, body.model_dump(mode="json")) for symptom, body in faults]
        library.store.save_map(document_id, bodies)
    except Exception:
        logger.exception("Arıza haritası çıkarılamadı")
        library.store.set_status(document_id, "failed")


def compare_told(client: genai.Client, store: Store, library: Library, fault: Fault) -> None:
    """Ustanın anlattığı işleri makinenin belgeleriyle karşılaştırır, sonuçlanan kaydedilir."""
    pages = library.pages(fault.machine_id)
    for cause in fault.causes:
        if cause.relation != "unchecked" or not cause.text:
            continue
        if not pages:
            cause.relation = "absent"
            continue
        try:
            review, _ = review_step(client, MODEL, pages, fault.symptom, cause.text)
            cause.relation = review.relation
            cause.manual = review.manual and step_out(review.manual)
        except Exception:
            logger.exception("Ustanın anlattığı iş karşılaştırılamadı, sonra yeniden denenir")
    store.update_fault(fault.id, fault.body())


@router.get("/machines/{machine_id}/documents")
def list_documents(machine: MachineDep, store: StoreDep) -> list[DocumentOut]:
    return store.documents(machine.id)


@router.post("/machines/{machine_id}/documents", status_code=201)
def upload_document(
    title: Annotated[Title, Query()],
    pdf: Annotated[bytes, Body(media_type="application/pdf")],
    machine: MachineDep,
    client: ClientDep,
    library: LibraryDep,
    background: BackgroundTasks,
) -> DocumentOut:
    try:
        document_id = library.add(machine.id, title, pdf)
    except BadDocument as error:
        raise HTTPException(422, str(error)) from error
    return start_reading(document_id, client, library, background)


@router.post("/documents/{document_id}/map", status_code=202)
def start_reading(
    document_id: UUID, client: ClientDep, library: LibraryDep, background: BackgroundTasks
) -> DocumentOut:
    """Haritası olmayan belgeyi okumaya başlar. Onaylanmış harita bu yolla silinmez."""
    document = library.store.start_reading(document_id)
    if document is None:
        raise HTTPException(409, "Bu belge silinmiş, okunuyor ya da haritası hazır.")
    background.add_task(read_map, client, library, document_id, document["title"])
    return DocumentOut(**document)


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: UUID, library: LibraryDep) -> None:
    if not library.remove(document_id):
        raise HTTPException(404, "Belge bulunamadı.")


@router.get("/documents/{document_id}/pages/{number}")
def read_page(
    document_id: UUID, number: int, library: LibraryDep, quote: Annotated[list[str], Query()] = []
) -> Response:
    image = library.render(document_id, number, quote)
    if image is None:
        raise HTTPException(404, "Belgede böyle bir sayfa yok.")
    return Response(image, media_type="image/png", headers={"Cache-Control": "max-age=86400"})


@router.get("/machines/{machine_id}/faults")
def list_faults(machine: MachineDep, store: StoreDep) -> list[Fault]:
    return load_faults(store, machine.id)


@router.post("/machines/{machine_id}/stories", status_code=201)
def tell_story(
    story: Story, machine: MachineDep, client: ClientDep, store: StoreDep
) -> list[Fault]:
    """Ustanın anlattığını listeye çevirir. Usta onaylayana kadar kullanılmaz."""
    try:
        faults = extract_story(client, MODEL, story.text)
    except Exception as error:
        logger.exception("Ustanın anlattığı listeye çevrilemedi")
        raise HTTPException(502, "Şu an listeye çeviremedim. Birazdan tekrar dene.") from error
    if not faults:
        raise HTTPException(
            422, "Bundan bir arıza çıkaramadım. Ne olduğunu ve önce neye baktığını anlat."
        )
    bodies = [(symptom, body.model_dump(mode="json")) for symptom, body in faults]
    ids = store.add_told_faults(machine.id, bodies)
    return [fault for fault in load_faults(store, machine.id) if fault.id in ids]


@router.put("/faults/{fault_id}/approval")
def approve_fault(
    fault_id: UUID,
    approval: Approval,
    client: ClientDep,
    store: StoreDep,
    library: LibraryDep,
    background: BackgroundTasks,
) -> Fault:
    row = store.get_fault(fault_id)
    if row is None:
        raise HTTPException(404, "Arıza bulunamadı.")
    fault = Fault(**row, **row.pop("body"))
    for index, text in approval.fixes.items():
        if 0 <= index < len(fault.causes) and text and not fault.causes[index].text:
            cause = fault.causes[index]
            cause.text = text
            cause.sources.append(SourceOut(label=STORY_LABEL, page=None, quote=text))
    fault.approved = True
    store.update_fault(fault_id, fault.body(), approved=True)
    if fault.document is None:
        background.add_task(compare_told, client, store, library, fault)
    return fault


@router.delete("/faults/{fault_id}", status_code=204)
def delete_fault(fault_id: UUID, store: StoreDep) -> None:
    if not store.delete_fault(fault_id):
        raise HTTPException(404, "Arıza bulunamadı.")
