"""Makinelerin belgeleri. Dosyalar veritabanında, sayfa metinleri bellekte durur."""

from dataclasses import replace
from pathlib import Path
from uuid import UUID

from pypdfium2 import PdfiumError

from .common import ROOT
from .manual import Page, count_pages, load_pages, render_page
from .store import Store

CARVER_PATH = ROOT / "belgeler" / "carver-12-25-ton.pdf"
CARVER_ID = UUID("c0000000-0000-4000-8000-000000000001")

MAX_BYTES = 25 * 1024 * 1024
MIN_CHARS = 200  # Bundan az yazı varsa belge büyük olasılıkla taranmış resimdir

# Belgelerin tamamı her soruda modele gider. Bu sınır aşılınca önce ilgili sayfaları seçen bir
# arama gerekir.
MAX_CHARS = 400_000

# Modele verilen sayfa numarası: ikinci belge 1001'den başlar, iki belgenin 5. sayfası karışmaz.
PAGES_PER_DOCUMENT = 1000


class BadDocument(Exception):
    """Belge kullanılamıyor, nedeni teknisyene gösterilir."""


class Library:
    def __init__(self, store: Store):
        self.store = store
        self._pages: dict[UUID, list[Page]] = {}

    def add_sample(self, path: Path = CARVER_PATH) -> None:
        """Örnek presin kılavuzu yüklenmiş belge gibi durur. Telifli olduğu için repoda yok."""
        if path.exists() and not self.store.has_document(CARVER_ID):
            pdf = path.read_bytes()
            self.store.add_document(
                "pres-3", "Carver kılavuzu", pdf, count_pages(pdf), CARVER_ID
            )

    def document_pages(self, document_id: UUID, title: str) -> list[Page]:
        if document_id not in self._pages:
            pdf = self.store.get_pdf(document_id)
            self._pages[document_id] = load_pages(pdf, title, str(document_id)) if pdf else []
        return self._pages[document_id]

    def pages(self, machine_id: str) -> list[Page]:
        return [
            replace(page, offset=index * PAGES_PER_DOCUMENT)
            for index, row in enumerate(self.store.documents(machine_id))
            for page in self.document_pages(row["id"], row["title"])
        ]

    def add(self, machine_id: str, title: str, pdf: bytes) -> UUID:
        if len(pdf) > MAX_BYTES:
            raise BadDocument("Dosya çok büyük. En çok 25 MB yüklenebilir.")
        try:
            pages = load_pages(pdf, title)
        except PdfiumError as error:
            raise BadDocument("Bu dosya PDF olarak açılamadı.") from error
        length = sum(len(page.text) for page in pages)
        if length < MIN_CHARS:
            raise BadDocument(
                "Bu PDF'te okunabilir yazı yok, taranmış olabilir. Yazısı seçilebilen bir PDF yükle."
            )
        count = count_pages(pdf)
        if count >= PAGES_PER_DOCUMENT or MAX_CHARS < length + sum(
            len(page.text) for page in self.pages(machine_id)
        ):
            raise BadDocument("Makinenin belgeleri toplamda çok uzun oldu. Yalnızca bakım bölümünü yükle.")
        return self.store.add_document(machine_id, title, pdf, count)

    def remove(self, document_id: UUID) -> bool:
        self._pages.pop(document_id, None)
        return self.store.delete_document(document_id)

    def render(self, document_id: UUID, number: int, quotes: list[str]) -> bytes | None:
        pdf = self.store.get_pdf(document_id)
        try:
            return render_page(pdf, number, quotes) if pdf else None
        except IndexError:
            return None
