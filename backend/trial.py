"""Ekransız deneme: aynı soruları seçilen modellere sorar, kaynağı, hızı ve maliyeti yazar.

Kullanım: python trial.py claude-haiku-5-5 claude-sonnet-5-6
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import anthropic

from assistant.answer import NoAnswerError, ask
from assistant.manual import load_pages

MANUAL = Path(__file__).parent.parent / "belgeler" / "carver-12-25-ton.pdf"

# Soru ve cevabın dayanması beklenen sayfalar. Boş küme: "bulamadım" beklenir.
QUESTIONS = [
    ("Basınç yavaş yavaş düşüyor", {16, 18}),
    ("Pompalıyorum ama hiç basınç oluşmuyor", {16, 19}),
    ("Piston geri inmiyor", {16}),
    ("Plaka ısınmıyor", set()),
    ("Elektrik motoru çalışmıyor", set()),
]

# 1 milyon token için dolar: girdi, önbelleğe yazma, önbellekten okuma, çıktı.
# Haiku fiyatı 100 bin tokene kadar olan istekler içindir, bu kılavuz onun altındadır.
# https://platform.claude.com/docs/en/about-claude/pricing (25 Aralık 2026)
PRICES = {
    "claude-haiku-5-5": (0.10, 0.125, 0.01, 0.50),
    "claude-sonnet-5-6": (2.00, 2.50, 0.10, 10.00),
}


def cost(model: str, usage) -> float:
    counts = (
        usage.input_tokens,
        usage.cache_creation_input_tokens or 0,
        usage.cache_read_input_tokens or 0,
        usage.output_tokens,
    )
    return sum(n * price for n, price in zip(counts, PRICES[model])) / 1_000_000


def run_question(client, model, pages, question, expected):
    start = time.monotonic()
    try:
        answer, usage = ask(client, model, pages, question)
    except (NoAnswerError, anthropic.APIError) as error:
        return False, None, None, f"\n[HATA] {question}\n    {error}"
    seconds = time.monotonic() - start

    cited = {source.page for step in answer.checks for source in step.sources}
    passed = bool(cited & expected) if expected else not answer.found
    dollars = cost(model, usage)

    lines = [f"\n[{'GEÇTİ' if passed else 'KALDI'}] {question}  ({seconds:.1f} sn, ${dollars:.5f})"]
    if not answer.found:
        lines.append("    Bulamadım.")
    for name, steps in (
        ("Güvenlik", answer.safety if answer.found else []),
        ("Kontrol", answer.checks),
        ("En yakın", answer.nearest),
    ):
        for step in steps:
            lines.append(f"    {name}: {step.text}")
            for source in step.sources:
                page = f", s. {source.page}" if source.page else ""
                lines.append(f"        {source.label}{page}: {source.quote[:140]}")
    for text in answer.dropped:
        lines.append(f"    Elendi (kaynak veya etiket yok): {text}")
    return passed, seconds, dollars, "\n".join(lines)


def run_model(client, model, pages):
    # İlk soru kılavuzu önbelleğe yazar, diğerleri oradan okur.
    first = run_question(client, model, pages, *QUESTIONS[0])
    with ThreadPoolExecutor() as pool:
        rest = pool.map(lambda q: run_question(client, model, pages, *q), QUESTIONS[1:])
        return [first, *rest]


def main() -> int:
    models = sys.argv[1:]
    unknown = [model for model in models if model not in PRICES]
    if not models or unknown:
        print(f"Model yaz. Fiyatı tanımlı olanlar: {', '.join(PRICES)}")
        return 2

    pages = load_pages(MANUAL, "Carver 12/25 ton kılavuzu")
    client = anthropic.Anthropic(timeout=60.0, max_retries=1)
    with ThreadPoolExecutor() as pool:
        results = list(pool.map(lambda model: run_model(client, model, pages), models))

    for model, rows in zip(models, results):
        print(f"\n===== {model} =====")
        print("\n".join(row[3] for row in rows))
    print("\n===== Özet =====")
    for model, rows in zip(models, results):
        done = [row for row in rows if row[1] is not None]
        line = f"{model}: {sum(row[0] for row in rows)}/{len(rows)} soru geçti"
        if done:
            line += (
                f", en uzun {max(row[1] for row in done):.1f} sn"
                f", toplam ${sum(row[2] for row in done):.4f}"
            )
        print(line)
    return 0 if all(row[0] for rows in results for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
