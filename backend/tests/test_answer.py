from assistant.answer import (
    GENERAL_SAFETY_SOURCE,
    Draft,
    DraftStep,
    QuotedSource,
    build_input,
    verify,
)
from assistant.manual import Page

PAGES = [
    Page("Kılavuz", 7, "Turn the power off.\nUse a padlock or other\nsafe lockout device."),
    Page("Kılavuz", 16, "a) Close release valve. b) Contact factory for replacement."),
]
LOCK = QuotedSource(page=7, quote="Use a padlock or other safe lockout device.")
VALVE = QuotedSource(page=16, quote="Close release valve.")


def check(*sources: QuotedSource, kind: str = "check") -> DraftStep:
    return DraftStep(kind=kind, text="Adım", sources=list(sources))


def run(*steps: DraftStep):
    return verify(Draft(steps=list(steps)), PAGES)


def test_step_carries_page_and_original_sentence():
    (step,) = run(check(VALVE)).checks

    assert [(s.label, s.page, s.quote) for s in step.sources] == [
        ("Kılavuz", 16, "Close release valve.")
    ]


def test_line_breaks_in_manual_do_not_break_the_quote():
    assert run(check(LOCK, kind="safety")).safety


def test_step_without_source_is_dropped():
    answer = run(check(VALVE), check())

    assert len(answer.checks) == 1
    assert len(answer.dropped) == 1


def test_invented_quote_is_dropped():
    assert not run(check(QuotedSource(page=16, quote="Replace the heating element."))).found


def test_real_quote_on_wrong_page_is_dropped():
    assert not run(check(QuotedSource(page=7, quote="Close release valve."))).found


def test_unknown_page_is_dropped():
    assert not run(check(QuotedSource(page=99, quote="Close release valve."))).found


def test_too_short_quote_is_not_evidence():
    assert not run(check(QuotedSource(page=16, quote="release valve"))).found


def test_one_bad_source_drops_the_step():
    invented = QuotedSource(page=16, quote="Replace the oil every month.")

    assert not run(check(VALVE, invented)).found


def test_nearest_section_alone_means_not_found():
    answer = run(check(VALVE, kind="nearest"))

    assert not answer.found
    assert len(answer.nearest) == 1


def test_safety_card_is_added_when_manual_has_none():
    assert run(check(VALVE)).safety[0].sources == (GENERAL_SAFETY_SOURCE,)


def test_question_comes_after_the_manual():
    text = build_input(PAGES, "Basınç düşüyor")

    assert text.index('<sayfa no="7">') < text.index('<sayfa no="16">')
    assert text.endswith("Basınç düşüyor")
