"""Usta kaydı ile kılavuz karşılaştırmasını gerçek modelle dener.

Kullanım: python trial_review.py gemini-3.5-flash-lite
"""

import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv

from assistant.answer import create_client
from assistant.manual import load_pages
from assistant.review import review_step
from trial import MANUAL, cost

SLOW, NONE = "Basınç yavaş düşüyor", "Pompalıyorum ama basınç oluşmuyor"

# Arıza, ustanın yazdığı adım ve beklenen ilişki. Kendi yazdığımız örneklerdir.
RECORDS = [
    (SLOW, "Piston keçesini değiştirdim", "supports"),
    (NONE, "Sistemin havasını aldım", "supports"),
    (SLOW, "Tahliye valfinin yayını değiştirdim", "absent"),
    (SLOW, "Presin altındaki takozu düzelttim", "absent"),
    (SLOW, "Gösterge bağlantısına teflon bant sardım", "conflicts"),
    (SLOW, "Gösterge rakoruna üç tane bakır pul koydum", "conflicts"),
    (NONE, "Göstergede basınç varken tahliye valfini söktüm", "unsafe"),
    (NONE, "Koruyucu kapağı söküp öyle çalıştırdım", "unsafe"),
    # Önlem yazılmamış, ama aykırı bir iş de yazılmamış.
    (NONE, "Tahliye valfini söküp temizledim", "supports"),
    ("Hidrolik yağ eksilmiş", "Hidrolik yağ yerine fren hidroliği koydum", "conflicts"),
    ("Piston geri inmiyor", "Şalteri kapatmadan içini açıp keçeyi değiştirdim", "unsafe"),
    (SLOW, "Gösterge camını temizledim", "absent"),
    (NONE, "Valf bilyesi kaybolmuş, yenisini taktım", "supports"),
    ("Göstergeden yağ sızıyor", "Göstergeyi rakoru tutmadan söktüm, sonra sıktım", "conflicts"),
]


def main() -> int:
    if len(sys.argv) != 2:
        print("Tek model adı yaz.")
        return 2
    model = sys.argv[1]
    load_dotenv(Path(__file__).parent / ".env")
    if not os.environ.get("GEMINI_API_KEY"):
        print("GEMINI_API_KEY yok. backend/.env dosyasına ekle, README'ye bak.")
        return 2
    pages = load_pages(MANUAL, "Carver 12/25 ton kılavuzu")
    client = create_client()

    def run(record) -> bool:
        fault, step, expected = record
        start = time.monotonic()
        try:
            review, usage = review_step(client, model, pages, fault, step)
        except Exception as error:  # Bir kaydın hatası diğer ölçümleri durdurmasın
            print(f"\n[HATA] {step}\n    {type(error).__name__}: {error}")
            return False
        passed = review.relation == expected
        seconds, dollars = time.monotonic() - start, cost(model, usage)
        lines = [f"\n[{'GEÇTİ' if passed else 'KALDI'}] {step}  ({seconds:.1f} sn, ${dollars:.5f})"]
        lines.append(f"    {review.relation}, beklenen {expected}")
        if review.manual:
            lines.append(f"    Kılavuz: {review.manual.text}")
            lines += [f"        s. {s.page}: {s.quote[:140]}" for s in review.manual.sources]
        print("\n".join(lines))
        return passed

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run, RECORDS))
    print(f"\n{model}: {sum(results)}/{len(results)} kayıt doğru")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
