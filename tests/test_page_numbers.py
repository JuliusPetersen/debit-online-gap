import csv
"""Every marked number on the page must match facts.json or the bank model, and every link to a file must resolve."""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

import bank_model as bm  # noqa: E402
import build_page as bp  # noqa: E402

HTML = (ROOT / "public" / "index.html").read_text()
FACTS = json.loads((ROOT / "data" / "derived" / "facts.json").read_text())


def test_fact_spans_match_facts():
    spans = re.findall(r'<span data-fact="([a-z0-9_]+)" data-fmt="([a-z0-9]+)">([^<]+)</span>', HTML)
    assert len(spans) >= 10
    for key, fmt, shown in spans:
        assert shown == bp.FORMATS[fmt](FACTS[key]), (key, shown)


def test_model_spans_match_bank_model():
    base = bm.scenario("base")
    shown = dict(re.findall(r'<span data-model="([a-z_]+)">([^<]+)</span>', HTML))
    assert shown["base_payments"] == f"{round(base['payments'], -3):,.0f}"
    assert shown["base_uplift"] == f"{base['uplift_vs_baseline'] * 100:.0f}%"
    assert shown["base_net"] == f"€{round(base['net_eur'], -3):,.0f}"


def test_local_links_resolve():
    for ref in re.findall(r'(?:href|src)="([^"#:]+)"', HTML):
        assert (ROOT / "public" / ref).exists(), ref


def test_page_is_marked_as_independent_and_unindexed():
    assert '<meta name="robots" content="noindex">' in HTML
    assert "Not affiliated with, commissioned or endorsed by Visa" in HTML
    assert not re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", HTML), "no email address on the page"


def test_issuer_tiles_show_their_state():
    states = re.findall(r'<span class="state">([^<]+)</span>', HTML)
    allowed = {label for _, label in bp.STATE.values()}
    assert len(states) == 23
    assert set(states) <= allowed, set(states) - allowed
    with open(ROOT / "research" / "issuer_benchmark.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    for short, (_, label) in bp.STATE.items():
        assert states.count(label) == sum(r["online_short"] == short for r in rows), short


def test_no_internal_workflow_notes_in_public_files():
    for path in [ROOT / "research" / "issuer_benchmark.csv", ROOT / "public" / "index.html", ROOT / "sources.md"]:
        text = path.read_text().lower()
        for word in ["main session", "parallel extract", "fetch tool", "subagent"]:
            assert word not in text, (path.name, word)
