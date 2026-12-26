import pytest
from fakes import BALL, INVENTED, VALVE, FakeGemini, ask, rows

from assistant.answer import Step, words
from assistant.common import get_client
from assistant.faultmap import (
    Cause,
    DraftStory,
    Fault,
    ambiguous,
    diagnose,
    extract_story,
    resolve,
)
from assistant.library import CARVER_ID, CARVER_PATH
from assistant.main import app
from assistant.proofread import Row, contradicts, numbers_match, proofread
from assistant.shapes import StepOut

pytestmark = pytest.mark.skipif(
    not CARVER_PATH.exists(), reason="Kılavuz PDF'i indirilmemiş, README'ye bak"
)

SLOW = "Basınç yavaş düşüyor"


def cause(text, source=VALVE, work="look", **values):
    return {
        "cause": f"{text} nedeni",
        "question": f"{text} mi?",
        "work": work,
        "fix": text,
        "sources": [source],
        **values,
    }


def fault(symptom, *causes, limit=None, warnings=()):
    return {
        "symptom": symptom,
        "limit": limit,
        "warnings": list(warnings),
        "causes": list(causes),
    }


@pytest.fixture
def fresh(api, clean, database):
    """Örnek belgenin haritası henüz çıkarılmamış."""
    app.state.store.set_status(CARVER_ID, "new")
    return api


def read_map(api, *faults):
    app.dependency_overrides[get_client] = lambda: FakeGemini(faults=faults)
    return api.post(f"/api/documents/{CARVER_ID}/map")


def approve(api, fault_id, gemini=None, **body):
    app.dependency_overrides[get_client] = lambda: gemini or FakeGemini()
    return api.put(f"/api/faults/{fault_id}/approval", json=body)


def faults_of(api, machine="pres-3"):
    return api.get(f"/api/machines/{machine}/faults").json()


@pytest.fixture
def mapped(fresh):
    read_map(
        fresh,
        fault(SLOW, cause("Bilyeyi değiştir", BALL, "open"), cause("Valfi kapat")),
        fault("Basınç hızlı düşüyor", cause("Valfi kapat")),
    )
    for item in faults_of(fresh):
        approve(fresh, item["id"])
    return fresh


def test_only_sourced_causes_enter_the_map(fresh):
    good = cause("Valfi kapat")
    invented = cause("Rezistansı değiştir", INVENTED)
    assert read_map(fresh, fault(SLOW, good, invented), fault("Isınmıyor", invented)).json()[
        "status"
    ] == "reading"

    (item,) = faults_of(fresh)
    assert [c["text"] for c in item["causes"]] == ["Valfi kapat"]
    assert item["causes"][0]["sources"][0]["document"] == str(CARVER_ID)
    assert not item["approved"]
    (document,) = fresh.get("/api/machines/pres-3/documents").json()
    assert document["status"] == "ready"
    assert read_map(fresh).status_code == 409  # Onaylanacak harita yanlışlıkla silinmez


def test_failed_reading_can_be_repeated(fresh):
    app.dependency_overrides[get_client] = lambda: FakeGemini(error=TimeoutError())
    fresh.post(f"/api/documents/{CARVER_ID}/map")

    assert fresh.get("/api/machines/pres-3/documents").json()[0]["status"] == "failed"
    assert read_map(fresh, fault(SLOW, cause("Valfi kapat"))).status_code == 202


def test_map_is_not_used_before_a_person_approves_it(fresh):
    read_map(fresh, fault(SLOW, cause("Valfi kapat")))
    step = {"kind": "check", "text": "Kılavuzdan.", "sources": [VALVE]}
    answer = ask(fresh, FakeGemini([step], known=[1])).json()

    assert answer["diagnosis"] is None and answer["checks"]


def test_approved_map_asks_the_easy_question_first(mapped):
    gemini = FakeGemini()
    answer = ask(mapped, gemini).json()

    assert [c["text"] for c in answer["diagnosis"]["causes"]] == ["Valfi kapat", "Bilyeyi değiştir"]
    assert answer["found"] and answer["checks"] == []
    assert answer["safety"][0]["sources"][0]["label"] == "genel bilgi"
    assert gemini.inputs == {}  # Cümle haritadakinin aynısı, modele hiç gidilmez


def test_unclear_symptom_is_asked_back(mapped, database):
    answer = ask(mapped, FakeGemini(known=[1, 2]), text="Basınç düşüyor").json()

    assert answer["choices"] == [SLOW, "Basınç hızlı düşüyor"]
    assert answer["question_id"] is None and not answer["safety"]
    assert mapped.get("/api/machines/pres-3/open-questions").json() == []


def test_found_cause_is_recorded_and_not_asked_again(mapped, database):
    question_id = ask(mapped, FakeGemini()).json()["question_id"]
    record = mapped.post(f"/api/questions/{question_id}/records", json={"cause_index": 0})
    assert record.status_code == 201
    assert mapped.post(
        f"/api/questions/{question_id}/records", json={"cause_index": 5}
    ).status_code == 422

    answer = ask(mapped, FakeGemini()).json()
    assert answer["past_fixes"][0]["text"] == "Valfi kapat"
    assert [c["text"] for c in answer["diagnosis"]["causes"]] == ["Bilyeyi değiştir"]


def test_manual_is_read_again_when_every_cause_is_ruled_out(mapped):
    first = ask(mapped, FakeGemini()).json()["question_id"]
    gemini = FakeGemini(question=SLOW, tried=[1, 2])
    ask(mapped, gemini, text="Hiçbiri değil", previous_id=first)

    assert "- Valfi kapat" in gemini.inputs["Draft"]


def test_measured_limit_is_not_suggested_again(fresh):
    quote = {"page": 18, "quote": "should not exceed 800 lbs"}
    limit = {"text": "800 lb düşüş normaldir.", "sources": [quote]}
    read_map(fresh, fault(SLOW, cause("Valfi kapat"), limit=limit))
    approve(fresh, faults_of(fresh)[0]["id"])
    first = ask(fresh, FakeGemini()).json()
    assert first["diagnosis"]["limit"]["text"] == "800 lb düşüş normaldir."

    step = {"kind": "check", "text": "Kaybı ölç, 800 lb altında mı?", "sources": [quote]}
    gemini = FakeGemini([step], question=SLOW, tried=[1, 2])
    answer = ask(fresh, gemini, text="Hiçbiri değil", previous_id=first["question_id"]).json()
    assert answer["checks"] == []


STORY = "Çapak hattı durursa önce sensöre bakarım, kirliyse silerim. Kayış kopmuşsa makine dönerken takarım."


def told(quote="sensöre bakarım", fix="Sensörü sil", unsafe_quote=""):
    values = {"cause": "Sensör kirli", "question": "Sensör kirli mi?", "work": "look"}
    return {**values, "fix": fix, "quote": quote, "unsafe_quote": unsafe_quote}


def tell(api, *causes, machine="capak-1", text=STORY):
    faults = [{"symptom": "Hat duruyor", "causes": list(causes)}] if causes else []
    app.dependency_overrides[get_client] = lambda: FakeGemini(told=faults)
    return api.post(f"/api/machines/{machine}/stories", json={"text": text})


def test_expert_story_becomes_a_source_after_approval(api, clean):
    (item,) = tell(api, told(), told("uydurma söz", "Motoru değiştir")).json()
    assert [c["text"] for c in item["causes"]] == ["Sensörü sil"]
    assert item["causes"][0]["sources"][0]["label"] == "usta anlatımı"
    assert api.get("/api/machines/capak-1").json()["examples"] == []

    approve(api, item["id"])
    answer = ask(api, FakeGemini(), machine="capak-1", text="hat duruyor").json()
    assert answer["diagnosis"]["causes"][0]["text"] == "Sensörü sil"
    assert answer["diagnosis"]["causes"][0]["relation"] == "absent"
    assert api.get("/api/machines/capak-1").json()["examples"] == ["Hat duruyor"]


def test_missing_fix_is_asked_to_the_expert(api, clean):
    (item,) = tell(api, told(fix="")).json()

    approved = approve(api, item["id"], fixes={"0": "Sensörü değiştir"}).json()
    assert approved["causes"][0]["text"] == "Sensörü değiştir"
    assert approved["causes"][0]["sources"][-1]["quote"] == "Sensörü değiştir"


def test_unsafe_story_is_never_asked(api, clean):
    unsafe = told("Kayış kopmuşsa", "Kayışı tak", "makine dönerken takarım")
    (item,) = tell(api, unsafe).json()
    approve(api, item["id"])

    answer = ask(api, FakeGemini(), machine="capak-1", text="Hat duruyor").json()
    assert faults_of(api, "capak-1")[0]["causes"][0]["relation"] == "unsafe"
    assert answer["diagnosis"] is None and not answer["found"]


def test_story_is_compared_with_the_manual(api, clean):
    (item,) = tell(api, told(), machine="pres-3").json()
    approve(api, item["id"], FakeGemini(relation="conflicts"))

    (compared,) = faults_of(api)
    assert compared["causes"][0]["relation"] == "conflicts"
    assert compared["causes"][0]["manual"]["sources"][0]["page"] == 16


def test_story_without_a_fault_is_rejected(api, clean):
    assert tell(api).status_code == 422
    assert faults_of(api, "capak-1") == []


def make_pdf(text):
    """Tek sayfalık en küçük PDF."""
    stream = f"BT /F1 12 Tf 40 700 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R"
        b" /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    table = b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    head = b"xref\n0 6\n0000000000 65535 f \n" + table
    return pdf + head + b"trailer << /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % len(pdf)


def upload(api, pdf, title="Bakım notu", machine="capak-1"):
    return api.post(
        f"/api/machines/{machine}/documents",
        params={"title": title},
        content=pdf,
        headers={"Content-Type": "application/pdf"},
    )


def test_uploaded_document_is_read_and_can_be_deleted(api, clean):
    text = "Line stops when the sensor is dirty. Clean the sensor with a dry cloth. " * 4
    item = fault("Hat duruyor", cause("Sensörü sil", {"page": 1, "quote": "Clean the sensor"}))
    app.dependency_overrides[get_client] = lambda: FakeGemini(faults=[item])
    response = upload(api, make_pdf(text))
    document_id = response.json()["id"]

    assert response.status_code == 201 and response.json()["page_count"] == 1
    assert faults_of(api, "capak-1")[0]["causes"][0]["sources"][0]["label"] == "Bakım notu"
    assert api.get(f"/api/documents/{document_id}/pages/1").headers["content-type"] == "image/png"

    assert api.delete(f"/api/documents/{document_id}").status_code == 204
    assert faults_of(api, "capak-1") == api.get("/api/machines/capak-1/documents").json() == []


def test_unreadable_document_is_refused_with_a_reason(api):
    app.dependency_overrides[get_client] = lambda: FakeGemini()

    assert "PDF olarak açılamadı" in upload(api, b"merhaba").json()["detail"]
    assert "taranmış" in upload(api, make_pdf("Kapak")).json()["detail"]
    assert upload(api, make_pdf("Kapak"), title=" ").status_code == 422


def test_pages_of_two_documents_are_not_mixed(api, clean):
    text = "The heater plate is controlled by relay K4 in the cabinet. " * 5
    app.dependency_overrides[get_client] = lambda: FakeGemini()
    document_id = upload(api, make_pdf(text), "Isıtıcı eki", "pres-3").json()["id"]

    source = {"page": 1001, "quote": "controlled by relay K4"}
    step = {"kind": "check", "text": "K4 rölesine bak.", "sources": [source]}
    found = ask(api, FakeGemini([step]), text="Plaka soğuk").json()["checks"][0]["sources"][0]
    api.delete(f"/api/documents/{document_id}")

    assert (found["label"], found["page"], found["document"]) == ("Isıtıcı eki", 1, document_id)


def test_summary_groups_the_same_fault(mapped):
    for minutes in (20, 40, None):
        question_id = ask(mapped, FakeGemini(known=[1]), text=f"{SLOW} {minutes}").json()["question_id"]
        record = mapped.post(f"/api/questions/{question_id}/records", json={"cause_index": 0}).json()
        url = f"/api/records/{record['id']}/minutes"
        assert mapped.put(url, json={"minutes": minutes}).status_code == 204
        assert mapped.put(url, json={"minutes": 0}).status_code == 422

    (item,) = mapped.get("/api/machines/pres-3/summary").json()["faults"]
    assert (item["text"], item["count"], item["timed"]) == (SLOW, 3, 2)
    assert (item["average_minutes"], item["total_minutes"]) == (30, 60)


def make_fault(symptom, *causes, document=CARVER_ID, limit=None):
    values = {"id": CARVER_ID, "machine_id": "m", "approved": True, "limit": limit}
    return Fault(symptom=symptom, document=document, causes=list(causes), **values)


def make_cause(text, page=1, **values):
    source = {"label": "Kaynak", "page": page, "quote": "alıntı"}
    return Cause(cause=text, text=text, sources=[source], **values)


def test_questions_are_ordered_by_code():
    limit = StepOut(text="Normal.", sources=[])
    manual = make_fault("A", make_cause("sök", work="open"), make_cause("bak"), limit=limit)
    told_causes = [
        make_cause("çelişen", None, relation="conflicts"),
        make_cause("usta", None, relation="absent"),
        make_cause("Bak!", None),
        make_cause("tehlikeli", None, relation="unsafe"),
        make_cause("bekleyen", None, relation="unchecked"),
    ]
    faults = [manual, make_fault("A", *told_causes, document=None)]

    diagnosis = diagnose(faults)
    assert [c.text for c in diagnosis.causes] == ["usta", "Bak!", "sök", "çelişen"]
    assert diagnosis.limit == limit
    after = diagnose(faults, tried=[Step("Usta", ())])
    assert after.limit is None and [c.text for c in after.causes] == ["Bak!", "sök", "çelişen"]


def test_expert_and_manual_do_not_ask_the_same_cause_twice():
    source = {"label": "K", "page": 16, "quote": "a) Tighten gauge fitting.", "document": "d"}
    agreed = {"text": "Rakoru sık.", "sources": [source]}
    in_manual = Cause(cause="Gösterge gevşek", text="Gösterge rakorunu sık", sources=[source])
    expert = make_cause("Rakoru sık", None, relation="supports", manual=agreed)
    faults = [make_fault("A", in_manual, make_cause("bak")), make_fault("A", expert, document=None)]

    assert [c.text for c in diagnose(faults).causes] == ["Rakoru sık", "bak"]


def test_exact_symptom_is_not_ambiguous():
    fast, slow = make_fault("Hızlı düşüyor"), make_fault("Yavaş düşüyor")
    story = make_fault("Düşüyor", document=None)

    assert ambiguous([fast, slow, story]) == ["Hızlı düşüyor", "Yavaş düşüyor"]
    assert resolve("yavaş düşüyor", [fast, slow, story]) == [slow, story]
    assert ambiguous([slow, story]) == []


def test_number_must_come_from_the_source():
    assert numbers_match("20.000 lb, en çok 2 pul", ["20,000 lbs (two maximum)"])
    assert not numbers_match("10 dakikada 900 lb", ["800 lbs in 10 minutes"])


def test_correction_cannot_invent_a_number():
    rows_ = [Row({"text": "Valfi aç."}, ["Close valve."]), Row({"text": "3 pul koy."}, ["two washers"])]
    gemini = FakeGemini()
    gemini.outputs["Proof"]["problems"] = [
        {"number": 1, "field": "text", "problem": "ters", "text": "Valfi 5 tur kapat."},
        {"number": 1, "field": "text", "problem": "ters", "text": "Valfi kapat."},
        {"number": 9, "field": "text", "problem": "", "text": "Yok"},
    ]

    assert proofread(gemini, "model", rows_) == [True, False]
    assert rows_[0].fields["text"] == "Valfi kapat."


def test_turkish_capital_letters_are_the_same_words():
    assert words("Isıtıcı İÇ kapak") == words("ısıtıcı iç kapak")


def test_exact_symptom_needs_no_model(mapped):
    answer = ask(mapped, FakeGemini(error=TimeoutError())).json()
    assert answer["diagnosis"]["symptom"] == SLOW

    # Kayıt aynı arızadan geldiği için onu da modele sormak gerekmez.
    mapped.post(f"/api/questions/{answer['question_id']}/records", json={"cause_index": 0})
    again = ask(mapped, FakeGemini(error=TimeoutError())).json()
    assert len(again["past_fixes"]) == 1

    assert ask(mapped, FakeGemini(error=TimeoutError()), text="Tonaj azalıyor").status_code == 502


def test_story_in_other_words_is_still_matched_by_the_model(mapped):
    [story] = tell(mapped, told(), machine="pres-3").json()
    approve(mapped, story["id"])
    gemini = FakeGemini()
    ask(mapped, gemini)
    assert story["symptom"] in gemini.inputs["DraftMessage"]

    # Model cevap vermezse kılavuzdaki arıza yine açılır.
    assert ask(mapped, FakeGemini(error=TimeoutError())).json()["diagnosis"]["symptom"] == SLOW


QUOTES = ["a) Open release valve.", "a) Close release valve."]


@pytest.mark.parametrize(
    ("cause", "question", "text", "quotes", "reversed_meaning"),
    [
        ("Valf açık", "Valf açık mı?", "Valfi kapat.", QUOTES, False),
        ("Valf açık", "Valf açık mı?", "Valfi aç.", QUOTES, True),
        ("Valf açık", "Valf kapalı mı?", "Valfi kapat.", QUOTES, True),
        ("Yağ az", "Yağ seviyesi düşük mü?", "Yağ ekle.", ["Low oil level."], False),
        ("Kapı oturmamış", "Kapı açık mı?", "Kapıyı açıp yeniden kapat.", [], False),
        ("", "", "Valfe bak. Açıksa kapat.", ["Close release valve."], False),
        ("", "", "Valfi aç.", ["Close release valve."], True),
        ("", "", "Rakoru gevşet.", ["Tighten gauge fitting."], True),
    ],
)
def test_reversed_fix_is_caught_by_code(cause, question, text, quotes, reversed_meaning):
    fields = {"cause": cause, "question": question, "text": text}
    fields = {name: value for name, value in fields.items() if value}
    assert contradicts(fields, quotes) is reversed_meaning


def test_reversed_fix_never_enters_the_map(fresh):
    wrong = {**cause("Valfi aç."), "cause": "Valf açık", "question": "Valf açık mı?"}
    read_map(fresh, fault(SLOW, wrong, cause("Keçeyi değiştir")))
    assert [c["text"] for c in faults_of(fresh)[0]["causes"]] == ["Keçeyi değiştir"]


def test_reversed_story_is_asked_to_the_expert_again(api, clean):
    wrong = {**told(fix="Kapıyı aç"), "cause": "Kapı açık"}
    assert tell(api, wrong).json()[0]["causes"][0]["text"] == ""
