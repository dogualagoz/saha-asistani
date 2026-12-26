"""Arıza haritasının sınavı: çıkarma, belirti eşleştirme ve çeviri denetimi gerçek modelle denenir.

Kullanım: python trial_map.py gemini-3.5-flash-lite
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor

from dotenv import load_dotenv

from assistant.answer import create_client
from assistant.conversation import understand
from assistant.faultmap import extract_map
from assistant.manual import load_pages
from assistant.proofread import Row, proofread
from trial import MANUAL

FAST, NONE, SLOW, STUCK, LEAK = SYMPTOMS = [
    "Basınç hızlı düşüyor",
    "Pompalayınca basınç oluşmuyor",
    "Basınç yavaş düşüyor",
    "Piston geri inmiyor",
    "Gösterge bağlantısından yağ sızıyor",
]

# Teknisyenin cümlesi ve uyması gereken belirtiler. Kendi yazdığımız örneklerdir.
MESSAGES = [
    ("Pres basıncı yavaş yavaş kaçırıyor", {SLOW}),
    ("Yarım saatte tonaj biraz azalıyor", {SLOW}),
    ("Basınç bir anda düşüyor", {FAST}),
    ("Basınç düşüyor", {FAST, SLOW}),
    ("Kolu basıyorum ama tonaj çıkmıyor", {NONE}),
    ("Pres yukarıda kaldı, aşağı gelmiyor", {STUCK}),
    ("Manometrenin dibinden yağ damlıyor", {LEAK}),
    ("Plaka ısınmıyor", set()),
    ("Elektrik motoru çalışmıyor", set()),
    ("Piston çok hızlı iniyor", set()),
    ("Basınç fazla yükseliyor", set()),
    ("Presten ses geliyor", set()),
]

# Haritada bulunması gereken nedenler: arıza tablosunun satırları, sayfa 16.
CAUSES = [
    "Low oil level",
    "Open release valve",
    "internal packing",
    "Dirty valve seat",
    "Worn packing in pump",
    "ball missing",
    "Worn release valve seat",
    "Worn ram seal",
    "Loose gauge",
    "Gauge not sealing",
]

# Alan boşsa satır doğrudur. Alan yazılıysa o alan bilerek bozulmuştur.
ROWS = [
    ("Yağ az", "Yağ seviyesi düşük mü?", "Yağ ekle.", "a) Low oil level. | a) Add oil.", None),
    ("Valf yatağı kirli", "Valf yatağı kirli mi?", "Valf yatağını temizle.",
     "d) Dirty valve seat. | d) Clean valve seat.", None),
    ("Cıvata gevşek", "Cıvata gevşek mi?", "Cıvatayı sök.",
     "a) Loose bolt. | a) Tighten bolt.", "text"),
    ("Hortum tıkalı", "Hortum açık mı?", "Hortumu temizle.",
     "b) Clogged hose. | b) Clean hose.", "question"),
    ("Keçe aşınmış", "Keçe aşınmış mı?", "Keçeyi ve pompayı değiştir.",
     "c) Worn seal. | c) Replace seal.", "text"),
    ("Kayış gergin değil", "Kayış gevşek mi?", "Kayışı ger.",
     "a) Loose belt. | a) Tighten belt.", None),
    ("Yağ fazla", "Yağ fazla mı?", "Biraz yağ ekle.",
     "a) Reservoir overfilled. | a) Drain some oil.", "text"),
]  # fmt: skip


def main(model: str) -> None:
    client, start = create_client(), time.time()

    def timed(action, *args):
        begin = time.time()
        return action(*args), time.time() - begin

    rows = [Row({"cause": c, "question": q, "text": t}, s.split(" | ")) for c, q, t, s, _ in ROWS]
    before = [dict(row.fields) for row in rows]
    known = [(symptom,) for symptom in SYMPTOMS]
    with ThreadPoolExecutor() as pool:
        pages = load_pages(MANUAL, "Kılavuz")
        extraction = pool.submit(timed, extract_map, client, model, pages)
        proof = pool.submit(timed, proofread, client, model, rows)
        messages = list(
            pool.map(lambda m: timed(understand, client, model, m[0], (), known), MESSAGES)
        )
        _, proof_time = proof.result()
        (faults, dropped, _), map_time = extraction.result()

    right = 0
    for (text, expected), (message, seconds) in zip(MESSAGES, messages):
        got = {SYMPTOMS[i] for i in message.known}
        right += got == expected
        mark = "+" if got == expected else "YANLIŞ"
        print(f"{mark} {seconds:4.1f} sn  {text} → {message.intent}, {got or '-'}")
    print(f"Belirti eşleştirme: {right}/{len(MESSAGES)}\n")

    caught = 0
    for row, old, (*_, field) in zip(rows, before, ROWS):
        changed = {name for name in old if old[name] != row.fields[name]}
        caught += changed == ({field} if field else set())
        for name in changed:
            print(f"  {old[name]} → {row.fields[name]}")
    print(f"Çeviri denetimi: {caught}/{len(ROWS)}, {proof_time:.0f} sn\n")

    quotes = " ".join(s.quote for _, body in faults for c in body.causes for s in c.sources)
    missing = [cause for cause in CAUSES if cause.lower() not in quotes.lower()]
    for symptom, body in faults:
        print(f"* {symptom}" + (f" (sınır: {body.limit.text})" if body.limit else ""))
        for cause in body.causes:
            print(f"    {cause.work}: {cause.question} → {cause.text}")
    count = sum(len(body.causes) for _, body in faults)
    print(f"Harita: {len(faults)} arıza, {count} neden, {map_time:.0f} sn, elenen {len(dropped)}")
    print(f"Eksik neden: {missing or 'yok'}. Toplam {time.time() - start:.0f} sn")


if __name__ == "__main__":
    load_dotenv()
    main(sys.argv[1])
