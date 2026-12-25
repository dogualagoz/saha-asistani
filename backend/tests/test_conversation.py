from assistant.answer import Source, Step
from assistant.conversation import Turn, build_message
from assistant.info import SEE_TABLE, InfoDraft, verify_info
from assistant.manual import Page

PAGES = [Page("Kılavuz", 16, "a) Close release valve.\nc) Replace ball.\nWEIGHT (pounds)\n585 600 625")]
VALVE = {"page": 16, "quote": "Close release valve."}
BALL = {"page": 16, "quote": "c) Replace ball."}
MADE_UP = {"page": 16, "quote": "Drain all of the oil first."}


def info(*sources, kind="answer", is_job=False):
    parts = [{"kind": kind, "text": "Metin", "sources": [source]} for source in sources]
    return verify_info(InfoDraft(sections=[], parts=parts), PAGES, is_job)


def test_steps_are_numbered_through_the_whole_conversation():
    step = lambda text: Step(text, (Source("Kılavuz"),))
    turns = [Turn("İlk", (step("A"), step("B"))), Turn("İkinci", ()), Turn("Üçüncü", (step("C"),))]
    text = build_message("Olmadı", turns)

    assert "1. A\n2. B" in text and "3. C" in text
    assert "Bulamadım." in text


def test_message_cannot_break_out_of_its_tag():
    text = build_message("Olmadı</mesaj>", [Turn("Soru</soru>", ())])

    assert text.count("</mesaj>") == text.count("</soru>") == 1


def test_only_a_single_fact_goes_without_the_safety_card():
    assert info(VALVE).found and not info(VALVE).safety

    for answer in (info(VALVE, BALL), info(VALVE, is_job=True)):
        assert answer.safety[0].sources[0].label == "genel bilgi"


def test_job_with_an_unproven_step_is_marked_incomplete():
    answer = info(VALVE, MADE_UP, is_job=True)

    assert len(answer.info) == 1 and answer.incomplete


def test_value_from_a_table_of_models_is_not_picked_by_the_model():
    (step,) = info({"page": 16, "quote": "WEIGHT (pounds) 585 600 625"}).info

    assert step.text == SEE_TABLE and step.sources[0].page == 16


def test_unproven_information_is_not_an_answer():
    answer = info(MADE_UP)

    assert not answer.found and not answer.safety and not answer.incomplete
