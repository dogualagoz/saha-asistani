from anthropic.types import CitationCharLocation, TextBlock

from assistant.answer import GENERAL_SAFETY_SOURCE, build_documents, parse_answer
from assistant.manual import Page

PAGES = [Page("Kılavuz", 7, "Lock it out."), Page("Kılavuz", 16, "Close release valve.")]


def cited(text: str, index: int) -> TextBlock:
    citation = CitationCharLocation(
        type="char_location",
        cited_text=PAGES[index].text,
        document_index=index,
        document_title=None,
        start_char_index=0,
        end_char_index=len(PAGES[index].text),
    )
    return TextBlock(type="text", text=text, citations=[citation])


def plain(text: str) -> TextBlock:
    return TextBlock(type="text", text=text, citations=None)


def test_step_carries_page_and_original_sentence():
    answer = parse_answer([plain("KONTROL: "), cited("Tahliye valfini kapat.", 1)], PAGES)

    (step,) = answer.checks
    assert step.text == "Tahliye valfini kapat."
    assert [(s.page, s.quote) for s in step.sources] == [(16, "Close release valve.")]


def test_step_without_source_is_dropped():
    answer = parse_answer(
        [cited("KONTROL: Valfi kapat.", 1), plain("\nKONTROL: Yağı değiştir.")], PAGES
    )

    assert [step.text for step in answer.checks] == ["Valfi kapat."]
    assert answer.dropped == ["KONTROL: Yağı değiştir."]


def test_only_unsourced_steps_means_not_found():
    answer = parse_answer([plain("KONTROL: Rezistansı değiştir.")], PAGES)

    assert not answer.found


def test_untagged_text_is_dropped():
    answer = parse_answer([cited("Şunu da söyleyeyim, valfi kapat.", 1)], PAGES)

    assert not answer.found
    assert len(answer.dropped) == 1


def test_source_does_not_leak_into_next_line():
    answer = parse_answer(
        [plain("GUVENLIK: "), cited("Kilitle.\n", 0), plain("KONTROL: Yağı değiştir.")], PAGES
    )

    assert [step.text for step in answer.safety] == ["Kilitle."]
    assert not answer.found


def test_safety_card_is_added_when_manual_has_none():
    answer = parse_answer([cited("KONTROL: Valfi kapat.", 1)], PAGES)

    assert answer.safety[0].sources == (GENERAL_SAFETY_SOURCE,)


def test_every_page_is_citable():
    documents = build_documents(PAGES)

    assert all(document["citations"] == {"enabled": True} for document in documents)
    assert [document["title"] for document in documents] == ["Kılavuz, s. 7", "Kılavuz, s. 16"]
