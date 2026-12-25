"""Kılavuz PDF'ini sayfa sayfa metne çevirir."""

from dataclasses import dataclass
from pathlib import Path

import pypdfium2


@dataclass(frozen=True)
class Page:
    title: str
    number: int
    text: str


def load_pages(pdf_path: Path, title: str) -> list[Page]:
    """Metni olan sayfaları döndürür. Yalnızca çizim içeren sayfalar atlanır."""
    pdf = pypdfium2.PdfDocument(pdf_path)
    try:
        pages = []
        for index in range(len(pdf)):
            text = pdf[index].get_textpage().get_text_range().strip()
            if text:
                pages.append(Page(title=title, number=index + 1, text=text))
        return pages
    finally:
        pdf.close()
