"""WP-6 acceptance tests: the proof must run, the hypothesis must matter, and the codec must obey.

The Z3 half is checked by re-running `proofs.round_bound`; the codec half is checked on the six
telemetry objects, including the block that breaks the naive bound.
"""
from __future__ import annotations

import numpy as np

from bztqdi import flat
from experiments.bzt_ledger.datasets import objects
from proofs import round_bound


def test_z3_proof_passes() -> None:
    """`main` returns 0 only when every claim is unsat and the false claim is sat."""
    assert round_bound.main() == 0


def test_integrality_hypothesis_is_load_bearing() -> None:
    """Without `n` integer, Z3 finds a counter-example: n = 3/2, y = 3/2, c = 2."""
    assert str(round_bound._round_claim(True)) == "unsat"
    assert str(round_bound._round_claim(False)) == "sat"
    assert round_bound.counterexample_without_integrality() != "no counter-example"


def test_taper_lemma_is_proved() -> None:
    for k in (1, 5, 17, 32):
        for m in (2, 7, 31):
            assert str(round_bound._taper_claim(k, m)) == "unsat", (k, m)


def test_codec_meets_the_stated_bound_on_every_block() -> None:
    """|x - x_hat| <= tol*span + header_slack, over all six objects at three tolerances."""
    checked = 0
    for name, channels in objects().items():
        for channel, values in channels.items():
            x = np.asarray(values, dtype=float)
            x = x[np.isfinite(x)]
            for tol in (1e-2, 1e-3, 1e-4):
                rec = flat.decode_channel(flat.encode_channel(x, tol, block=64))
                for start in range(0, x.size, 64):
                    blk, got = x[start:start + 64], rec[start:start + 64]
                    lo, hi = float(blk.min()), float(blk.max())
                    bound = flat.stated_bound(lo, hi, tol)
                    assert float(np.max(np.abs(got - blk))) <= bound * 1.0000001, (
                        name, channel, tol, start, bound)
                    checked += 1
    assert checked > 100


def test_the_relative_promise_was_the_wrong_one() -> None:
    """Voyager-1 VY at 1e-4: span 5.36e-5, offset -16.4.

    The encoder's tolerance is absolute (`bits = log2(span/tol)`), so this block gets one bit and
    delivers 2.7e-5, which is under `tol = 1e-4`. The earlier revision compared it against
    `tol*span = 5.4e-9` -- a relative promise the encoder never made -- and called the result a
    proof gap. Both facts stay pinned here so the correction cannot be quietly undone.
    """
    x = np.asarray(objects()["Voyager1"]["VY"], dtype=float)
    x = x[np.isfinite(x)]
    blk = x[1408:1472]
    lo, hi = float(blk.min()), float(blk.max())
    rec = flat.decode_channel(flat.encode_channel(blk, 1e-4, block=64))
    relative = 1e-4 * (hi - lo)
    worst = float(np.max(np.abs(rec - blk)))
    assert worst > relative, (worst, relative)                 # the relative promise fails
    assert worst <= 1e-4                                       # the absolute one holds
    assert worst <= flat.stated_bound(lo, hi, 1e-4) * 1.0000001
    assert flat.bound_reachable(lo, hi, 1e-4) is True
    assert flat.bits_for(hi - lo, 1e-4) == 1
    assert flat.relative_bits(1e-4) == 14                      # what the relative promise needs


def test_header_slack_is_what_the_header_costs() -> None:
    """A constant block ships zero bits; its error is the header's alone."""
    x = np.full(64, 1e6 + 0.5)
    blob = flat.encode_channel(x, 1e-6, block=64)
    rec = flat.decode_channel(blob)
    assert len(blob) == flat.HEADER.itemsize          # one header, no payload
    assert float(np.max(np.abs(rec - x))) <= flat.header_slack(float(x.min()), float(x.max()))
