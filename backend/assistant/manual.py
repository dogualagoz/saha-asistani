"""Kılavuz PDF'ini okur, alıntıyı sayfada bulur ve sayfayı görüntüye çevirir."""

import io
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

import pypdfium2
from PIL import Image, ImageChops, ImageDraw

RENDER_SCALE = 2
HIGHLIGHT = (255, 224, 77)
SIMPLE_QUOTES = {"’": "'", "‘": "'", "“": '"', "”": '"'}

# PDFium aynı anda birden çok iş parçacığından çağrılamaz.
_pdfium_lock = Lock()


@dataclass(frozen=True)
class Page:
    title: str
    number: int
    text: str
    document: str | None = None
    offset: int = 0

    @property
    def key(self) -> int:
        """Modele verilen numara, makinenin bütün belgelerinde tektir."""
        return self.offset + self.number


def load_pages(source: Path | bytes, title: str, document: str | None = None) -> list[Page]:
    """Metni olan sayfaları döndürür. Yalnızca çizim içeren sayfalar atlanır."""
    with _pdfium_lock:
        pdf = pypdfium2.PdfDocument(source)
        try:
            texts = [page.get_textpage().get_text_range() for page in pdf]
        finally:
            pdf.close()
    return [
        Page(title=title, number=number, text=text, document=document)
        for number, text in enumerate(texts, start=1)
        if text.strip()
    ]


def _normalize(text: str) -> tuple[str, list[int]]:
    """Boşluk, büyük harf ve tırnak farklarını siler. Her harfin eski yerini de verir."""
    chars: list[str] = []
    positions: list[int] = []
    for position, char in enumerate(text):
        if char.isspace():
            if chars and chars[-1] != " ":
                chars.append(" ")
                positions.append(position)
            continue
        for folded in SIMPLE_QUOTES.get(char, char).casefold():
            chars.append(folded)
            positions.append(position)
    if chars and chars[-1] == " ":
        chars.pop()
        positions.pop()
    return "".join(chars), positions


def locate(text: str, quote: str) -> tuple[int, int] | None:
    """Alıntının metindeki başlangıcını ve uzunluğunu verir. Geçmiyorsa None döner."""
    haystack, positions = _normalize(text)
    needle, _ = _normalize(quote)
    start = haystack.find(needle) if needle else -1
    if start < 0:
        return None
    first, last = positions[start], positions[start + len(needle) - 1]
    return first, last - first + 1


def count_pages(source: Path | bytes) -> int:
    """Yalnızca çizim içeren sayfalar da sayılır."""
    with _pdfium_lock:
        pdf = pypdfium2.PdfDocument(source)
        try:
            return len(pdf)
        finally:
            pdf.close()


def render_page(source: Path | bytes, number: int, quotes: list[str]) -> bytes:
    """Sayfayı PNG olarak verir. Sayfada geçen alıntıların üstünü işaretler."""
    with _pdfium_lock:
        pdf = pypdfium2.PdfDocument(source)
        try:
            if not 1 <= number <= len(pdf):
                raise IndexError(number)
            page = pdf[number - 1]
            image = page.render(scale=RENDER_SCALE).to_pil().convert("RGB")
            textpage = page.get_textpage()
            text = textpage.get_text_range()
            rects = []
            for quote in quotes:
                if found := locate(text, quote):
                    count = textpage.count_rects(*found)
                    rects.extend(textpage.get_rect(i) for i in range(count))
            height = page.get_height()
        finally:
            pdf.close()

    if rects:
        marks = Image.new("RGB", image.size, "white")
        draw = ImageDraw.Draw(marks)
        for left, bottom, right, top in rects:
            draw.rectangle(
                [
                    (left - 2) * RENDER_SCALE,
                    (height - top - 2) * RENDER_SCALE,
                    (right + 2) * RENDER_SCALE,
                    (height - bottom + 2) * RENDER_SCALE,
                ],
                fill=HIGHLIGHT,
            )
        image = ImageChops.multiply(image, marks)

    buffer = io.BytesIO()
    image.save(buffer, "PNG", optimize=True)
    return buffer.getvalue()
