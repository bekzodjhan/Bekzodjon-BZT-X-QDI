"""Tests for the ledger: the codec contract, the interpolation, and the bill.

Each test pins a claim the report makes, so a change in a codec, a price or an
interpolation rule breaks the build rather than the document:

  * the container honours its stated worst-case bound on every real object
  * uniform fixed point cannot beat its own span/2^b bound (so its row is trustworthy)
  * a lossless codec is charged only its float32 rounding, nothing more
  * bits-at-error interpolation is monotone in the target
  * the break-even speed really is where the two bills meet
  * cost scales linearly with the fleet and reduces to storage when CPU is free
  * the missing-data mask is priced and charged once, to everyone
  * the inventory hash matches the file on disk
  * the ZFP worker is actually isolated (a fresh process per measurement)
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib
import subprocess
import sys

import numpy as np
import pytest

from bztqdi import container
from experiments.bzt_ledger import cost, datasets, ledger

ROOT = pathlib.Path(__file__).resolve().parents[3]
RESULTS = ROOT / "experiments" / "bzt_ledger" / "results"
def _zfp_usable() -> bool:
    """A present-but-broken zfpy must skip the same tests as an absent one."""
    if importlib.util.find_spec("zfpy") is None:
        return False
    probe = subprocess.run([sys.executable, "-c", "import zfpy"], capture_output=True, timeout=120)
    return probe.returncode == 0


HAVE_ZFP = _zfp_usable()
needs_zfp = pytest.mark.skipif(not HAVE_ZFP, reason="zfpy is an optional competitor")


@pytest.fixture(scope="module")
def goa() -> dict:
    obj, _ = datasets.clean(datasets.objects()["GOES16"])
    return obj


@pytest.fixture(scope="module")
def rows(goa) -> list[dict]:
    """One real object, every tolerance, measured once for the whole module."""
    zres = ledger.zfp("GOES16")
    return ledger.object_rows("GOES16", goa, zres)


# ------------------------------------------------------------- codec contract

@pytest.mark.parametrize("tol", (1e-2, 1e-3))
def test_container_honours_its_bound(goa, tol):
    blob = container.encode_object(goa, tol)
    rec, meta = container.decode_object(blob)
    for k, v in goa.items():
        span = float(np.ptp(v))
        assert float(np.max(np.abs(rec[k] - v))) <= tol * span


def test_container_goes_down_to_one_part_in_ten_million(goa):
    """1e-8 of span is reachable; the codec still honours the bound there."""
    blob = container.encode_object(goa, 1e-8)
    rec, _ = container.decode_object(blob)
    for k, v in goa.items():
        assert float(np.max(np.abs(rec[k] - v))) <= 1e-8 * float(np.ptp(v))


def test_container_refuses_an_impossible_tolerance_instead_of_missing_it(goa):
    """Below the 32-bit residual floor the codec raises: no silent bound violation."""
    with pytest.raises(ValueError):
        container.encode_object(goa, 1e-12)


def test_bzt_never_beats_float64_size(rows):
    for r in rows:
        if r["method"] == "bzt2l":
            assert 0.5 < r["bits_per_value"] < 64.0


def test_fixed_point_cannot_beat_its_own_bound(rows):
    """uint16 error must be at most span/65535 per channel; if not, the row lies."""
    for r in rows:
        if r["method"].startswith("uint16"):
            assert r["worst_err_rel_span"] <= 1.0 / 65535 + 1e-12


def test_lossless_is_charged_only_its_float_rounding(rows):
    fp32 = [r for r in rows if r["method"] == "float32+lzma6"]
    assert fp32
    for r in fp32:
        assert 0 < r["worst_err_rel_span"] < 1e-5


# ---------------------------------------------------------------- interpolation

@needs_zfp
def test_bits_at_error_is_monotone(rows):
    for method in ("bzt2l", "zfp_fixed_accuracy"):
        lo = ledger.bits_at_error(rows, method, 1e-2)
        hi = ledger.bits_at_error(rows, method, 1e-4)
        assert lo is not None and hi is not None
        assert hi > lo


def test_bits_at_error_refuses_an_unreachable_target(rows):
    """A method that never reaches 1e-9 must not be given an invented number."""
    assert ledger.bits_at_error(rows, "uint16+lzma6", 1e-9) is None


@needs_zfp
def test_curve_is_sorted_and_has_two_methods(rows):
    for method in ("bzt2l", "zfp_fixed_accuracy"):
        pts = ledger.curve(rows, method)
        assert len(pts) >= 2
        assert pts == sorted(pts)


# ------------------------------------------------------------------------ cost

def test_annual_cost_matches_a_hand_calculation():
    w = {"name": "t", "satellites": 1, "channels": 1, "hz": 1.0}
    prices = {"storage_usd_per_tb_month": 20.0, "egress_usd_per_gb": 0.0,
              "cpu_usd_per_core_hour": 0.0, "retention_months": 12,
              "analytics_passes_per_year": 0}
    samples = 365 * 24 * 3600
    c = cost.annual_cost(8.0, 100.0, 100.0, w, prices)
    expected = samples * 8.0 / 8.0 / 1e12 * 20.0 * 12.0
    assert c["storage_usd"] == pytest.approx(expected, rel=1e-9)
    assert c["total_usd"] == pytest.approx(expected, rel=1e-9)


def test_cost_scales_linearly_with_the_fleet():
    w1 = {"name": "a", "satellites": 1, "channels": 48, "hz": 1.0}
    w12 = {"name": "b", "satellites": 12, "channels": 48, "hz": 1.0}
    a = cost.annual_cost(6.0, 1.0, 100.0, w1)["total_usd"]
    b = cost.annual_cost(6.0, 1.0, 100.0, w12)["total_usd"]
    assert b == pytest.approx(12 * a, rel=1e-9)


def test_break_even_speed_really_evens_the_bill():
    prices = dict(cost.PRICES)
    be = cost.breakeven_encode_mb_s(6.0, 11.0, 300.0, 300.0, 100.0, prices)
    workload = {"name": "t", "satellites": 1, "channels": 48, "hz": 1.0}
    mine = cost.annual_cost(6.0, be, 100.0, workload, prices)["total_usd"]
    rival = cost.annual_cost(11.0, 300.0, 300.0, workload, prices)["total_usd"]
    assert mine == pytest.approx(rival, rel=0.02)


def test_faster_encoder_never_costs_more():
    curve = cost.net_saving_curve(6.0, 11.0, 300.0, 300.0, 100.0)
    savings = [c["saving_usd"] for c in curve]
    assert all(b >= a - 1e-12 for a, b in zip(savings, savings[1:]))


def test_prices_are_positive_and_documented():
    for key, value in cost.PRICES.items():
        assert value > 0, key


# ---------------------------------------------------------------- missing data

def test_missing_mask_is_priced_and_charged_once():
    raw = datasets.objects()["OMNI2"]
    clean, stats = datasets.clean(raw)
    assert 0.0 < stats["missing_fraction"] < 0.05
    assert stats["mask_bytes"] > 0
    assert stats["n_kept"] < stats["n_original"]
    total_clean = sum(v.size for v in clean.values())
    assert total_clean == stats["n_kept"]


def test_every_method_pays_the_same_mask(goa):
    _, stats = datasets.clean(datasets.objects()["GOES16"])
    zres = ledger.zfp("GOES16")
    rows = ledger.object_rows("GOES16", goa, zres, n_original=stats["n_original"],
                              mask_bytes=stats["mask_bytes"])
    for r in rows:
        assert r["bytes"] - r["payload_bytes"] == stats["mask_bytes"]


# ------------------------------------------------------------------- integrity

def test_inventory_hashes_match_the_files_on_disk():
    for row in datasets.inventory():
        path = next(datasets.DATA.rglob(row["file"]))
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"]


@needs_zfp
def test_zfp_worker_runs_in_its_own_process():
    proc = subprocess.run(
        [sys.executable, "-m", "experiments.bzt_ledger.zfp_worker", "GOES16", "rate", "4"],
        cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert proc.returncode == 0, proc.stderr[-300:]
    payload = json.loads(proc.stdout)
    assert payload["mode"] == "rate" and payload["bytes"] > 0
    assert 0.0 < payload["worst_err_rel_span"] < 1.0


@needs_zfp
def test_zfp_worker_rejects_an_unknown_mode():
    proc = subprocess.run(
        [sys.executable, "-m", "experiments.bzt_ledger.zfp_worker", "GOES16", "nonsense", "1"],
        cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert proc.returncode != 0


def test_ledger_csv_covers_every_object_and_method():
    path = ROOT / "experiments/bzt_ledger/results/ledger.csv"
    if not path.exists():
        pytest.skip("ledger not generated yet")
    import csv
    with path.open(encoding="utf-8") as fh:
        data = list(csv.DictReader(fh))
    assert {"bzt2l", "zfp_fixed_accuracy", "float32+lzma6"} <= {r["method"] for r in data}
    assert len({r["object"] for r in data}) >= 5


def test_tuning_is_pinned() -> None:
    """The measured win: tuning buys a little, and every row still beats zfp by a wide margin."""
    import json

    data = json.loads((RESULTS / "tuned.json").read_text(encoding="utf-8"))
    rows = data["rows"]
    assert len(rows) == 18
    for row in rows:
        assert row["tuned_bits"] <= row["default_bits"] * 1.0001, row
        assert row["tuned_worst_err"] <= float(row["param"]) * 1.0000001, row
        assert row["gain_vs_zfp"] > 1.0, row

    tuned = sum(r["tuned_bits"] for r in rows)
    default = sum(r["default_bits"] for r in rows)
    zfp = sum(r["zfp_bits"] for r in rows)
    assert 1 - tuned / zfp >= 0.55, (tuned, zfp)          # 57.1 % measured
    assert 1 - tuned / default >= 0.04, (tuned, default)  # 4.6 % measured
    assert min(r["gain_vs_zfp"] for r in rows) >= 1.35
    assert max(r["gain_vs_zfp"] for r in rows) >= 7.0


def test_tuning_uses_the_small_block_set() -> None:
    """The lever must be real, not decoration: the 64..4096 set has to win somewhere."""
    import json

    rows = json.loads((RESULTS / "tuned.json").read_text(encoding="utf-8"))["rows"]
    small = [r for r in rows if r["tuned_blocks"] == "small"]
    assert len(small) >= 8, len(small)
    assert all(r["tuned_backend"] == "lzma6" for r in rows)


def test_search_bytes_are_unchanged() -> None:
    """The optimised search must ship the same streams: sha256 of 60 real channels."""
    from bztqdi import twolayer

    want = json.loads((RESULTS / "encode_hashes.json").read_text(encoding="utf-8"))
    objs = datasets.objects()
    for key, digest in want.items():
        name, tol, channel = key.split("|")
        blob, _ = twolayer.encode_best(objs[name][channel], float(tol))
        assert hashlib.sha256(blob).hexdigest() == digest, key


def test_fast_path_is_pinned() -> None:
    """Speed is bought with bits, and the price is small: 26.7x for +6.9 %."""
    rows = json.loads((RESULTS / "fast_path.json").read_text(encoding="utf-8"))
    tuned = {(r["object"], r["param"]): r for r in
             json.loads((RESULTS / "tuned.json").read_text(encoding="utf-8"))["rows"]}
    assert len(rows) == 18
    for row in rows:
        assert row["worst"] <= float(row["param"]) * 1.0000001, row
        assert row["fast_bits"] < tuned[(row["object"], row["param"])]["zfp_bits"], row
        assert row["fast_bits"] <= tuned[(row["object"], row["param"])]["tuned_bits"] * 1.30, row
    overhead = sum(r["fast_bits"] for r in rows) / sum(
        tuned[(r["object"], r["param"])]["tuned_bits"] for r in rows) - 1
    assert overhead <= 0.08, overhead
    speeds = [tuned[(r["object"], r["param"])]["tuned_encode_s"] / r["fast_encode_s"] for r in rows]
    assert sorted(speeds)[len(speeds) // 2] >= 20.0, speeds
