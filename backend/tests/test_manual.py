from pathlib import Path

import pytest

from assistant.manual import load_pages

MANUAL = Path(__file__).parents[2] / "belgeler" / "carver-12-25-ton.pdf"


@pytest.mark.skipif(not MANUAL.exists(), reason="Kılavuz PDF'i indirilmemiş, README'ye bak")
def test_manual_pages_keep_their_numbers():
    pages = {page.number: page.text for page in load_pages(MANUAL, "Kılavuz")}

    assert "padlock" in pages[7]
    assert "Worn release valve seat" in pages[16]
    assert "should not exceed 800 lbs" in pages[18]
    assert "should show 0" in pages[19]
