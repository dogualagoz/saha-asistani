from types import SimpleNamespace
from uuid import uuid4

import pytest

from assistant import answer as answer_module
from assistant.answer import (
    GENERAL_SAFETY_SOURCE,
    Draft,
    DraftStep,
    PastFix,
    QuotedSource,
    Source,
    Step,
    build_input,
    send,
    verify,
)
from assistant.manual import Page

PAGES = [
    Page("Kılavuz", 7, "Turn the power off.\nUse a padlock or other\nsafe lockout device."),
    Page(
        "Kılavuz",
        16,
        "Slow drop in pressure a) Close release valve. b) Contact factory for replacement.",
    ),
]
LOCK = QuotedSource(page=7, quote="Use a padlock or other safe lockout device.")
VALVE = QuotedSource(page=16, quote="Close release valve.")


def check(*sources: QuotedSource, kind: str = "check", work: str = "look") -> DraftStep:
    return DraftStep(kind=kind, work=work, text=work, sources=list(sources))


def run(*steps: DraftStep, history=()):
    draft = Draft(sections=[], steps=list(steps), same_fault=range(1, len(history) + 1))
    return verify(draft, PAGES, history)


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


def test_power_cut_card_always_comes_first():
    assert run(check(VALVE)).safety[0].sources == (GENERAL_SAFETY_SOURCE,)

    answer = run(check(LOCK, kind="safety"), check(VALVE))
    assert [step.sources[0].page for step in answer.safety] == [None, 7]


def test_easy_checks_come_before_replacing_parts():
    answer = run(*(check(VALVE, work=work) for work in ("replace", "look", "open")))

    assert [step.text for step in answer.checks] == ["look", "open", "replace"]


def test_step_that_already_worked_is_not_repeated_in_the_list():
    worked = Step("Valfi kapat.", (Source("Kılavuz", 16, "a) Close release valve."),))
    history = [PastFix(uuid4(), ("Basınç düşüyor",), worked, count=1)]
    factory = QuotedSource(page=16, quote="Contact factory for replacement.")

    fault = QuotedSource(page=16, quote="Slow drop in pressure")
    for extra in ((), (fault,)):
        steps = check(*extra, VALVE), check(*extra, factory, work="replace")
        assert [step.text for step in run(*steps, history=history).checks] == ["replace"]

    shared = Step("Valfi kapat.", (Source("Kılavuz", 16, fault.quote), *worked.sources))
    history = [PastFix(uuid4(), ("Basınç düşüyor",), shared, count=1)]
    answer = run(check(fault, VALVE), check(fault, factory, work="replace"), history=history)
    assert [step.text for step in answer.checks] == ["replace"]

    only_repeated = run(check(VALVE), check(VALVE, kind="nearest"), history=history)
    assert only_repeated.found
    assert only_repeated.checks == only_repeated.nearest == []


def test_own_step_does_not_hide_the_manual():
    own = PastFix(uuid4(), ("Basınç düşüyor",), Step("Keçeyi sildim", ()), count=1)

    assert run(check(VALVE), history=[own]).checks


class BusyGemini:
    def __init__(self, *status_codes):
        self.interactions = self
        self.status_codes = list(status_codes)

    def create(self, **request):
        if self.status_codes:
            error = RuntimeError("Gemini hatası")
            error.status_code = self.status_codes.pop(0)
            raise error
        return "cevap"


def test_busy_model_is_asked_again(monkeypatch):
    monkeypatch.setattr(answer_module, "time", SimpleNamespace(sleep=lambda seconds: None))

    assert send(BusyGemini(503, 503)) == "cevap"
    with pytest.raises(RuntimeError):
        send(BusyGemini(503, 503, 503))


@pytest.mark.parametrize("status_code", [429, None])
def test_quota_and_timeout_are_not_repeated(status_code):
    gemini = BusyGemini(status_code)

    with pytest.raises(RuntimeError):
        send(gemini)
    assert not gemini.status_codes


def test_section_titles_are_repeated_next_to_the_question():
    contents = Page("Kılavuz", 3, "5.3 Pressure Loss........ 18")
    section = Page("Kılavuz", 18, "5.3 Pressure Loss \nAll systems lose pressure.\n22.5 Metric Tons")
    text = build_input([contents, section], "Basınç düşüyor")

    assert text.count("5.3 Pressure Loss (s. 18)") == 1
    assert "(s. 3)" not in text
    assert text.index("</sayfa>") < text.index("(s. 18)") < text.index("Basınç düşüyor")


def test_question_comes_after_the_manual():
    text = build_input(PAGES, "Basınç düşüyor")

    assert text.index('<sayfa no="7">') < text.index('<sayfa no="16">')
    assert text.endswith("Basınç düşüyor")
