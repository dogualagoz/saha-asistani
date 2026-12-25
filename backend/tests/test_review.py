import pytest

from assistant.answer import NoAnswerError, QuotedSource
from assistant.manual import Page
from assistant.review import DraftReview, verify_review

PAGES = [Page("Kılavuz", 18, "Using thread sealant is not recommended.")]
GENUINE = QuotedSource(page=18, quote="Using thread sealant is not recommended.")
INVENTED = QuotedSource(page=18, quote="Always use thread sealant.")


def review(relation, *sources):
    draft = DraftReview(relation=relation, text="Kılavuz bunu önermiyor.", sources=list(sources))
    return verify_review(draft, PAGES)


@pytest.mark.parametrize("relation", ["conflicts", "unsafe", "supports"])
def test_relation_is_shown_with_what_the_manual_says(relation):
    result = review(relation, GENUINE)

    assert result.relation == relation
    assert result.manual.sources[0].page == 18


@pytest.mark.parametrize("relation", ["conflicts", "unsafe"])
def test_conflict_without_genuine_quote_leaves_the_record_unchecked(relation):
    with pytest.raises(NoAnswerError):
        review(relation, INVENTED)


def test_support_without_genuine_quote_does_not_count():
    assert review("supports", INVENTED).relation == "absent"
    assert review("absent", GENUINE).manual is None
