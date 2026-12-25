"""Soruyu modele sorar ve cevabı kaynak kurallarına göre süzer.

Kuralları model değil bu dosya uygular: kaynağı olmayan satır elenir, güvenlik başa
gelir, kontrol adımı kalmazsa cevap "bulamadım" olur.
"""

from dataclasses import dataclass, field

from .manual import Page

SYSTEM_PROMPT = """\
Fabrikadaki bakım teknisyenine yardım ediyorsun. Tek bilgi kaynağın sana verilen \
belgelerdir. Kendi bilgini ekleme.

Cevabı satır satır yaz. Her satır tek bir adımdır ve şu etiketlerden biriyle başlar:
GUVENLIK: Bu işe başlamadan önce yapılması gereken güvenlik adımı.
KONTROL: Arızayı bulmak veya gidermek için yapılacak adım. En kolay kontrolden başla.
YAKIN: Sorunun cevabı belgelerde yoksa, soruya en yakın bölümün ne anlattığı.

Belgelerde sorulan arızanın cevabı yoksa KONTROL satırı yazma, yalnızca bir YAKIN satırı \
yaz. Benzer görünen başka bir arızanın adımlarını cevap gibi sunma.

Her satırı dayandığı belge cümlesiyle kaynaklandır. En çok 2 GUVENLIK ve 5 KONTROL satırı \
yaz. Türkçe, kısa emir cümleleri kullan. Sayıları ve birimleri belgedeki gibi bırak. Bu \
satırların dışında hiçbir şey yazma."""

SAFETY, CHECK, NEAREST = "GUVENLIK", "KONTROL", "YAKIN"


@dataclass(frozen=True)
class Source:
    label: str
    page: int | None = None
    quote: str = ""


# Belgeden güvenlik adımı çıkmazsa gösterilir. Metni bir insan onaylamalıdır.
GENERAL_SAFETY_TEXT = "Enerjiyi kes ve kilitle. Basıncın sıfır olduğunu göstergeden gör."
GENERAL_SAFETY_SOURCE = Source(label="genel bilgi")


@dataclass(frozen=True)
class Step:
    text: str
    sources: tuple[Source, ...]


@dataclass
class Answer:
    safety: list[Step] = field(default_factory=list)
    checks: list[Step] = field(default_factory=list)
    nearest: list[Step] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)

    @property
    def found(self) -> bool:
        return bool(self.checks)


class NoAnswerError(Exception):
    """Model cevabı tamamlamadı. "Bulamadım" ile karıştırılmamalıdır."""


def build_documents(pages: list[Page]) -> list[dict]:
    """Her sayfa ayrı belge olur, böylece belge sırası doğrudan sayfayı verir."""
    documents = [
        {
            "type": "document",
            "source": {"type": "text", "media_type": "text/plain", "data": page.text},
            "title": f"{page.title}, s. {page.number}",
            "citations": {"enabled": True},
        }
        for page in pages
    ]
    documents[-1]["cache_control"] = {"type": "ephemeral"}
    return documents


def parse_answer(blocks: list, pages: list[Page]) -> Answer:
    lines: list[tuple[str, list[Source]]] = [("", [])]
    for block in blocks:
        if block.type != "text":
            continue
        sources = [
            Source(
                label=pages[citation.document_index].title,
                page=pages[citation.document_index].number,
                quote=" ".join(citation.cited_text.split()),
            )
            for citation in block.citations or []
        ]
        for position, part in enumerate(block.text.split("\n")):
            if position:
                lines.append(("", []))
            text, line_sources = lines[-1]
            if part.strip():
                line_sources.extend(s for s in sources if s not in line_sources)
            lines[-1] = (text + part, line_sources)

    answer = Answer()
    groups = {SAFETY: answer.safety, CHECK: answer.checks, NEAREST: answer.nearest}
    for line, line_sources in lines:
        tag, separator, text = line.strip().partition(":")
        group = groups.get(tag.strip())
        if not line.strip():
            continue
        if not separator or group is None or not text.strip() or not line_sources:
            answer.dropped.append(line.strip())
            continue
        group.append(Step(text=text.strip(), sources=tuple(line_sources)))

    if answer.checks and not answer.safety:
        answer.safety.append(Step(GENERAL_SAFETY_TEXT, (GENERAL_SAFETY_SOURCE,)))
    return answer


def ask(client, model: str, pages: list[Page], question: str):
    """Cevabı ve kullanım bilgisini döndürür."""
    response = client.messages.create(
        model=model,
        max_tokens=16000,
        output_config={"effort": "medium"},
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": [*build_documents(pages), {"type": "text", "text": question}],
            }
        ],
    )
    if response.stop_reason != "end_turn":
        raise NoAnswerError(f"Model cevabı tamamlamadı: {response.stop_reason}")
    return parse_answer(response.content, pages), response.usage
