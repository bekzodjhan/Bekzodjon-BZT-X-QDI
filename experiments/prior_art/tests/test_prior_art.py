"""WP-7 acceptance tests: the table must be shaped, complete, honest, and generated from the JSON."""
from __future__ import annotations

import pathlib

from experiments.prior_art import check_sources, run
from experiments.prior_art.check_sources import load

ROOT = pathlib.Path(__file__).resolve().parents[3]
DOC = ROOT / "docs" / "PRIOR_ART.md"


def test_sources_are_well_formed() -> None:
    sources = load()
    assert len(sources) >= 10
    assert check_sources.check_shape(sources) == []


def test_the_table_is_generated_from_the_json() -> None:
    assert run.main() == 0
    text = DOC.read_text(encoding="utf-8")
    for row in load():
        assert row["url"] in text, row["id"]
        assert row["title"][:40] in text, row["id"]


def test_honesty_ratio() -> None:
    """Most of this work is measured application, not invention; the table has to say so."""
    sources = load()
    known = sum(1 for r in sources if r["verdict"] == "KNOWN")
    assert known / len(sources) >= 0.5, known
    assert sum(1 for r in sources if r["verdict"] == "NEW") <= 2


def test_every_row_says_what_remains_ours() -> None:
    for row in load():
        assert row["ours"].strip(), row["id"]
        assert row["covers"].strip(), row["id"]
        assert row["verified"].strip(), row["id"]


def test_the_doc_lists_what_to_stop_claiming() -> None:
    text = DOC.read_text(encoding="utf-8")
    for phrase in ("zfp", "posit", "SZ3", "KIVI", "Pinsker", "Gappa"):
        assert phrase in text, phrase
