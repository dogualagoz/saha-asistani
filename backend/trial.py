"""Ekransız deneme: aynı soruları seçilen modellere sorar, kaynağı, hızı ve maliyeti yazar.

Kullanım: python trial.py gemini-3.5-flash-lite gemini-helium
"""

import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv
from google import genai

from assistant.answer import ask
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

# Ücretli katmanda 1 milyon token için dolar: girdi, önbellekten okuma, çıktı.
# Çıktı fiyatına düşünme de dahildir. Ücretsiz katmanda fatura çıkmaz.
# https://ai.google.dev/gemini-api/docs/pricing (25 Aralık 2026)
PRICES = {
    "gemini-3.5-flash-lite": (0.30, 0.03, 2.50),
    "gemini-helium": (1.50, 0.075, 7.50),
}


def cost(model: str, usage) -> float:
    cached = usage.total_cached_tokens or 0
    counts = (
        (usage.total_input_tokens or 0) - cached,
        cached,
        (usage.total_output_tokens or 0) + (usage.total_thought_tokens or 0),
    )
    return sum(n * price for n, price in zip(counts, PRICES[model])) / 1_000_000


def run_question(client, model, pages, question, expected):
    start = time.monotonic()
    try:
        answer, usage = ask(client, model, pages, question)
    except Exception as error:  # Bir sorunun hatası diğer ölçümleri durdurmasın
        return False, None, None, f"\n[HATA] {question}\n    {type(error).__name__}: {error}"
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
    for step in answer.dropped:
        lines.append(f"    Elendi (alıntı doğrulanamadı): {step.text}")
        lines.extend(f"        s. {s.page}: {s.quote[:140]}" for s in step.sources)
    return passed, seconds, dollars, "\n".join(lines)


def run_model(client, model, pages):
    # İlk soru kılavuzu önbelleğe alır, diğerleri oradan okuyabilir.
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

    load_dotenv(Path(__file__).parent / ".env")
    if not os.environ.get("GEMINI_API_KEY"):
        print("GEMINI_API_KEY yok. backend/.env dosyasına ekle, README'ye bak.")
        return 2

    pages = load_pages(MANUAL, "Carver 12/25 ton kılavuzu")
    client = genai.Client()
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
