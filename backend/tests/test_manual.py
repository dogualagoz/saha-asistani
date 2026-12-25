from pathlib import Path

import pytest

from assistant.manual import load_pages, locate

MANUAL = Path(__file__).parents[2] / "belgeler" / "carver-12-25-ton.pdf"


@pytest.mark.skipif(not MANUAL.exists(), reason="Kılavuz PDF'i indirilmemiş, README'ye bak")
def test_manual_pages_keep_their_numbers():
    pages = {page.number: page.text for page in load_pages(MANUAL, "Kılavuz")}

    assert "padlock" in pages[7]
    assert "Worn release valve seat" in pages[16]
    assert "should not exceed 800 lbs" in pages[18]
    assert "should show 0" in pages[19]


def test_quote_is_located_across_line_breaks_and_case():
    text = "Notice.\r\nUse a padlock or\r\nother safe “lockout” device."
    start, length = locate(text, 'use a padlock or other safe "lockout"')

    assert text[start : start + length] == "Use a padlock or\r\nother safe “lockout”"


def test_missing_quote_is_not_located():
    assert locate("Close release valve.", "Open release valve") is None
    assert locate("Close release valve.", "  ") is None
