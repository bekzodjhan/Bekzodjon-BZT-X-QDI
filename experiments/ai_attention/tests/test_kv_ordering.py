"""A quantised cache must be *used*, not merely paid for.

v0.5 - v0.8 called `kv_store` after the attention scores were formed, so quantised keys were
counted in the bytes and then ignored. Every key probe returned exactly zero gain, which is how
this was found. These tests fail if the ordering ever regresses.
"""
from __future__ import annotations

import pathlib

import numpy as np
import pytest

from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import long_text

DATA = pathlib.Path(__file__).resolve().parents[3] / "data" / "gpt2"
needs_model = pytest.mark.skipif(not (DATA / "model.safetensors").exists(),
                                 reason="GPT-2 weights are not present")


def _model_and_ids(tokens: int = 64):
    tok, model = Tokenizer(), GPT2()
    return model, tok.encode(long_text())[:tokens]


@needs_model
def test_quantised_keys_change_the_logits() -> None:
    model, ids = _model_and_ids()
    exact = model.forward(ids)

    def kill_keys(k, v, layer):
        return np.zeros_like(k), v

    broken = model.forward(ids, kv_store=kill_keys)
    assert not np.allclose(exact, broken, atol=1e-6), "the keys were not used at all"


@needs_model
def test_quantised_values_change_the_logits() -> None:
    model, ids = _model_and_ids()
    exact = model.forward(ids)

    def kill_values(k, v, layer):
        return k, np.zeros_like(v)

    broken = model.forward(ids, kv_store=kill_values)
    assert not np.allclose(exact, broken, atol=1e-6), "the values were not used at all"


@needs_model
def test_an_identity_store_changes_nothing() -> None:
    model, ids = _model_and_ids()
    exact = model.forward(ids)
    again = model.forward(ids, kv_store=lambda k, v, layer: (k, v))
    assert np.array_equal(exact, again)


@needs_model
def test_key_noise_is_visible_in_the_scores() -> None:
    """A key-only perturbation must move the attention rows, not just the value mix."""
    model, ids = _model_and_ids()
    maps_exact = model.forward(ids, want_attention=True)[1]

    def coarse_keys(k, v, layer):
        return np.round(k * 4.0) / 4.0, v

    maps_coarse = model.forward(ids, want_attention=True, kv_store=coarse_keys)[1]
    drift = max(float(np.abs(a - b).max()) for a, b in zip(maps_exact, maps_coarse))
    assert drift > 1e-6
