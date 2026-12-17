"""The deck's numbers must come from the data and the bank model, not from typed text."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

import bank_model as bm  # noqa: E402
import deck_content as dc  # noqa: E402
from pptx import Presentation  # noqa: E402

FACTS = json.loads((ROOT / "data" / "derived" / "facts.json").read_text())


def all_text():
    parts = []
    for s in dc.slides():
        for key in ("title", "subtitle", "source"):
            parts.append(s.get(key, ""))
        for key in ("bullets", "notes", "lines", "left", "right"):
            parts.extend(s.get(key, []) or [])
        for head, body in s.get("boxes", []):
            parts += [head, body]
        for key in ("table", "side_table"):
            if key in s:
                parts += [c for row in s[key]["rows"] for c in row]
    return " ".join(parts)


def test_headline_numbers_match_facts():
    text = all_text()
    assert f"{FACTS['de_online_share_n'] * 100:.1f}%" in text
    assert f"{FACTS['eu_online_share_n'] * 100:.1f}%" in text
    assert f"{FACTS['at_online_share_n'] * 100:.1f}%" in text


def test_bank_case_matches_model():
    r = bm.results()
    text = all_text()
    assert f"{round(r['base']['uplift_vs_baseline'] * 100)}%" in text
    assert f"{bm.pilot_sample_size():,}" in text
    assert f"€{round(r['base']['net_eur'], -3):,.0f}" in text


def test_pptx_has_all_slides_and_charts():
    prs = Presentation(ROOT / "public" / "downloads" / "debit-online-gap-deck.pptx")
    assert len(prs.slides) == len(dc.slides())
    charts = sum(1 for s in prs.slides for sh in s.shapes if sh.has_chart)
    assert charts == sum(1 for s in dc.slides() if "chart" in s)


def test_shapes_stay_on_the_slide():
    prs = Presentation(ROOT / "public" / "downloads" / "debit-online-gap-deck.pptx")
    for n, s in enumerate(prs.slides, start=1):
        for sh in s.shapes:
            assert sh.left >= 0 and sh.top >= 0, (n, sh.name)
            assert sh.left + sh.width <= prs.slide_width, (n, sh.name)
            assert sh.top + sh.height <= prs.slide_height, (n, sh.name)
