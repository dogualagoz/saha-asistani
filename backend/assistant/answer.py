"""Soruyu Gemini'ye sorar ve cevabı kaynak kurallarına göre süzer.

Model her adım için sayfa numarası ve birebir alıntı verir, ama ona güvenilmez: alıntı
o sayfada gerçekten geçmiyorsa adım elenir. Güvenliği başa alan ve kontrol adımı
kalmayınca "bulamadım" diyen de bu dosyadır.
"""

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from .manual import Page

SYSTEM_PROMPT = """\
Fabrikadaki bakım teknisyenine yardım ediyorsun. Tek bilgi kaynağın sana verilen kılavuz \
sayfalarıdır. Kendi bilgini ekleme.

Cevabı adımlara böl. Her adımın türü şunlardan biridir:
safety: Bu işe başlamadan önce yapılması gereken güvenlik adımı.
check: Arızayı bulmak veya gidermek için yapılacak adım. En kolay kontrolden başla.
nearest: Sorunun cevabı kılavuzda yoksa, soruya en yakın bölümün ne anlattığı.

Kılavuzda sorulan arızanın cevabı yoksa check yazma, yalnızca bir nearest yaz. Benzer \
görünen başka bir arızanın adımlarını cevap gibi sunma.

En çok 2 safety ve 5 check yaz. Adımları Türkçe ve kısa emir cümleleriyle yaz. Sayıları \
ve birimleri kılavuzdaki gibi bırak.

Her adımı dayandığı cümleyle kaynaklandır. Alıntıyı kılavuzdan harfi harfine kopyala: \
çevirme, kısaltma, üç nokta koyma, ayrı yerlerdeki metinleri birleştirme. Bir adım birden \
çok yere dayanıyorsa her biri için ayrı kaynak yaz."""

# Daha kısa alıntı hemen her sayfada bulunabileceği için kanıt sayılmaz.
MIN_QUOTE_WORDS = 3


class QuotedSource(BaseModel):
    page: int = Field(description="Alıntının bulunduğu sayfanın numarası.")
    quote: str = Field(description="Kılavuzdan harfi harfine kopyalanmış cümle.")


class DraftStep(BaseModel):
    kind: Literal["safety", "check", "nearest"]
    text: str = Field(description="Teknisyene gösterilecek kısa Türkçe metin.")
    sources: list[QuotedSource]


class Draft(BaseModel):
    """Modelin denetlenmemiş cevabı."""

    steps: list[DraftStep]


@dataclass(frozen=True)
class Source:
    label: str
    page: int | None = None
    quote: str = ""


# Kılavuzdan güvenlik adımı çıkmazsa gösterilir. Metni bir insan onaylamalıdır.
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
    dropped: list[DraftStep] = field(default_factory=list)

    @property
    def found(self) -> bool:
        return bool(self.checks)


class NoAnswerError(Exception):
    """Model cevabı tamamlamadı. "Bulamadım" ile karıştırılmamalıdır."""


def normalize(text: str) -> str:
    """Satır sonu, boşluk ve tırnak biçimi farklarını yok sayar, kelimelere dokunmaz."""
    for fancy, simple in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(fancy, simple)
    return " ".join(text.split()).casefold()


def is_genuine(source: QuotedSource, page_texts: dict[int, str]) -> bool:
    quote = normalize(source.quote)
    return len(quote.split()) >= MIN_QUOTE_WORDS and quote in page_texts.get(source.page, "")


def verify(draft: Draft, pages: list[Page]) -> Answer:
    """Tek bir alıntısı bile doğrulanamayan adımı eler."""
    titles = {page.number: page.title for page in pages}
    page_texts = {page.number: normalize(page.text) for page in pages}

    answer = Answer()
    groups = {"safety": answer.safety, "check": answer.checks, "nearest": answer.nearest}
    for step in draft.steps:
        if not step.sources or not all(is_genuine(s, page_texts) for s in step.sources):
            answer.dropped.append(step)
            continue
        sources = tuple(
            Source(label=titles[s.page], page=s.page, quote=" ".join(s.quote.split()))
            for s in step.sources
        )
        groups[step.kind].append(Step(text=step.text.strip(), sources=sources))

    if answer.checks and not answer.safety:
        answer.safety.append(Step(GENERAL_SAFETY_TEXT, (GENERAL_SAFETY_SOURCE,)))
    return answer


def build_input(pages: list[Page], question: str) -> str:
    """Kılavuz başta, soru sondadır: değişmeyen baş kısım önbellekten ucuza okunur."""
    manual = "\n\n".join(f'<sayfa no="{p.number}">\n{p.text}\n</sayfa>' for p in pages)
    return f"{manual}\n\nTeknisyenin sorusu: {question}"


def ask(client, model: str, pages: list[Page], question: str, timeout: float = 60.0):
    """Denetlenmiş cevabı ve kullanım bilgisini döndürür."""
    interaction = client.interactions.create(
        model=model,
        system_instruction=SYSTEM_PROMPT,
        input=build_input(pages, question),
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": Draft.model_json_schema(),
        },
        generation_config={"thinking_level": "low"},
        store=False,
        timeout=timeout,
    )
    if interaction.status != "completed":
        raise NoAnswerError(f"Model cevabı tamamlamadı: {interaction.status}")
    try:
        draft = Draft.model_validate_json(interaction.output_text or "")
    except ValidationError as error:
        raise NoAnswerError("Modelin cevabı beklenen biçimde değil") from error
    return verify(draft, pages), interaction.usage
