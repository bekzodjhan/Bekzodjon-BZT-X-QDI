"""Checks for the AI experiment: tokenizer, kernel, the real model, and the pinned claims."""
from __future__ import annotations

import csv
import json
import pathlib

import numpy as np
import pytest

from bztqdi import fast32, formats
from experiments.ai_attention.model import DATA

HERE = pathlib.Path(__file__).resolve().parents[1]
RESULTS = HERE / "results"
HAVE_MODEL = (DATA / "model.safetensors").exists()
needs_model = pytest.mark.skipif(not HAVE_MODEL, reason="GPT-2 weights are not present")


def _rows(name: str) -> list[dict]:
    with (RESULTS / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# ------------------------------------------------------------------ kernel

def test_kernel_is_bit_identical_to_the_reference() -> None:
    rng = np.random.default_rng(11)
    x = np.concatenate([rng.random(100_000), 1.0 - rng.random(100_000) * 1e-6])
    assert np.array_equal(fast32.encode(x), formats.bzt32_encode(x))
    assert np.array_equal(fast32.decode(fast32.encode(x)),
                          formats.bzt32_decode(formats.bzt32_encode(x)))


def test_bits_on_u_reads_the_residual_not_the_value() -> None:
    x = np.array([1.0 - 1e-7, 0.25])
    x_hat = np.array([1.0, 0.25])                 # binary32-style loss at magnitude 1
    bits = fast32.bits_on_u(x, x_hat)
    assert bits[0] == 0.0                          # the residual is gone
    assert bits[1] == fast32.CAP_BITS              # untouched value keeps the code width


def test_kernel_speed_is_pinned() -> None:
    kern = json.loads((RESULTS / "meta.json").read_text(encoding="utf-8"))["kernel"]
    assert kern["identical_to_reference"] is True
    assert kern["decode_max_abs_gap"] == 0.0
    # 10 M values: reported 72 ms encode / 53 ms decode on the recording machine
    assert kern["encode_ms"] < 200.0, kern
    assert kern["decode_ms"] < 200.0, kern


# ------------------------------------------------------------------ real model

@needs_model
def test_tokenizer_matches_the_published_gpt2_ids() -> None:
    from experiments.ai_attention.model import Tokenizer

    tok = Tokenizer()
    assert tok.encode("Hello world") == [15496, 995]
    assert tok.decode([15496, 995]) == "Hello world"


@needs_model
def test_model_predicts_plausible_next_tokens() -> None:
    from experiments.ai_attention.model import GPT2, Tokenizer

    tok, m = Tokenizer(), GPT2()
    ids = tok.encode("The capital of France is")
    logits = m.forward(ids)
    top5 = [tok.decode([int(i)]) for i in np.argsort(-logits[-1])[:5]]
    assert " Paris" in top5 or " France" in top5, top5


@needs_model
def test_model_perplexity_is_in_the_published_band() -> None:
    from experiments.ai_attention.model import GPT2, Tokenizer
    from experiments.ai_attention.run import nll
    from experiments.ai_attention.text import ALICE

    tok, m = Tokenizer(), GPT2()
    ids = tok.encode(ALICE)[:128]
    value = nll(m.forward(ids), ids)
    assert 2.0 < value < 5.0, value      # GPT-2 small on English prose sits near 3.2 nats


@needs_model
def test_kv_quantisation_honours_its_bound() -> None:
    from experiments.ai_attention import kv
    from experiments.ai_attention.model import GPT2, Tokenizer
    from experiments.ai_attention.text import ALICE

    tok, m = Tokenizer(), GPT2()
    ids = tok.encode(ALICE)[:64]
    cap: list = []
    m.forward(ids, capture_kv=cap)
    k, _ = cap[0]
    x = k[0]
    for tol in (1e-2, 1e-3):
        x_hat, nbytes = vocab = kv.quantise_block(x, tol)
        assert nbytes > 0
        span = float(np.ptp(x)) or 1.0
        assert float(np.max(np.abs(x_hat - x))) <= tol * span * 1.0000001, tol


# ------------------------------------------------------------------ pinned claims

def test_kv_claim_is_pinned() -> None:
    rows = {float(r["tolerance"]): r for r in _rows("kv.csv")}
    loose, tight = rows[1e-2], rows[1e-3]
    # the headline: 11.93 bits/value, 2.68x smaller than float32, NLL moved by 0.00026
    assert 11.5 <= float(loose["bits_per_value"]) <= 12.5, loose
    assert 2.5 <= float(loose["compression_vs_float32"]) <= 2.85, loose
    assert float(loose["nll_delta"]) < 0.002, loose
    assert loose["top1_same"] == "True"
    assert float(tight["bits_per_value"]) > float(loose["bits_per_value"])


def test_attention_map_claim_is_pinned() -> None:
    rows = _rows("maps.csv")
    per_head: dict[tuple[str, str], dict[str, float]] = {}
    pmax: dict[tuple[str, str], float] = {}
    for r in rows:
        key = (r["layer"], r["head"])
        per_head.setdefault(key, {})[r["format"]] = float(r["rel_out_err"])
        if r["format"] == "f32":
            pmax[key] = float(r["pmax_median"])
    med = {f: float(np.median([v[f] for v in per_head.values()]))
           for f in ("bf16", "f32", "bztr32", "posit32")}
    # The measured verdict, including the part that goes against the format:
    #   * posit32 is 7-20x better than binary32 at the same four bytes -> the right choice here
    #   * bfloat16 is ~10^5 worse -> unusable for attention storage
    assert med["posit32"] < med["f32"] / 5.0, med
    assert med["bf16"] > med["f32"] * 1e3, med
    #   * on 13 of 36 heads BZT-R32 is *exactly* binary32 (it is binary32 below 0.5)
    ratio = {k: v["bztr32"] / v["f32"] for k, v in per_head.items()}
    exact = [k for k, r in ratio.items() if abs(r - 1.0) < 1e-12]
    assert len(exact) >= 12, len(exact)
    #   * it never loses more than 6 % and wins up to 47 % on the remaining heads
    assert max(ratio.values()) <= 1.06, max(ratio.values())
    assert min(ratio.values()) <= 0.60, min(ratio.values())
    #   * concentrated heads (p_max > 0.5) gain 9 % in the median
    conc = [ratio[k] for k in ratio if pmax[k] > 0.5]
    assert float(np.median(conc)) <= 0.95, conc
