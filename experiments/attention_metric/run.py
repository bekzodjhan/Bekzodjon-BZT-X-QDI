"""WP-3: the metric that decides a KV row is the score error, not the per-value bound.

Two stores are compared at a comparable bit count on the same GPT-2 attention rows:

    int8          per-channel scale, error <= amax/510 per value   (a *tight* per-value bound)
    flat 8 bits   per-block tolerance, error <= tol*span per value (a *loose* per-value bound)

The per-value bound says int8 is the safer store. The measured attention damage says the
opposite (score error 3.2x worse, row drift 1.8x worse, more top-1 flips). This script finds out
why, and writes down the quantity that actually controls the row:

    delta_i = (q . (k_hat_i - k_i)) / sqrt(d)        score error per key
    eps     = max_i |delta_i|                        what the softmax sees
    E       = sum_i |q . (k_hat_i - k_i)| / sqrt(d)  the coherent bound on that maximum
    D       = ||p_hat - p||_1                        row shift
    KL      = KL(p || p_hat)

Lemma 1 (Pinsker):  KL >= D^2 / 2.
Lemma 2 (shift):    KL <= 2 * eps, because ln(sum p e^delta) <= eps and -sum p delta <= eps.
Theorem:            E >= eps always, and the per-value bound eps_i only reaches E through
                    sum_i |q_i| eps_i, so a store whose errors are *coherent* with q pays more
                    than one whose errors are bounded but incoherent.

The script reports the violations (there must be none for the lemmas), the tightness of each
bound, and which metric ranks rows by KL.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from bztqdi import flat
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import long_text

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
T = 512
BLOCK = 192
TOL = 0.03283884996322219      # the tolerance the KV sweep calibrated to ~8 bits


def int8_roundtrip(x: np.ndarray) -> np.ndarray:
    amax = np.abs(x).max(axis=0)
    amax = np.where(amax == 0, 1.0, amax)
    scale = amax / 255.0
    return np.round(x / scale).clip(-255, 255) * scale


def flat_roundtrip(x: np.ndarray) -> np.ndarray:
    return flat.decode_matrix(flat.encode_matrix(x, TOL, block=BLOCK))


def int8_stated(x: np.ndarray) -> float:
    """What int8 can promise from the data: half a step of the per-channel scale."""
    return float(np.abs(x).max(axis=0).max() / 510.0)


def flat_stated(x: np.ndarray) -> float:
    """What flat can promise from its headers: tol * span of the widest block."""
    worst = 0.0
    for i in range(x.shape[1]):
        channel = x[:, i]
        for start in range(0, channel.size, BLOCK):
            block = channel[start:start + BLOCK]
            worst = max(worst, TOL * float(np.ptp(block)))
    return worst


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    ra = np.argsort(np.argsort(a)).astype(np.float64)
    rb = np.argsort(np.argsort(b)).astype(np.float64)
    ra -= ra.mean()
    rb -= rb.mean()
    denom = np.sqrt((ra @ ra) * (rb @ rb))
    return float(ra @ rb / denom) if denom else 0.0


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(long_text())[:T]

    stores = {"int8": (int8_roundtrip, int8_stated), "flat 8 bits": (flat_roundtrip, flat_stated)}
    state: dict = {"tokens": T, "block": BLOCK, "tol": TOL, "stores": {}}

    for name, (quant, stated_of) in stores.items():
        rows = {"eps": [], "E": [], "D": [], "kl": [], "per_value": [], "stated": []}

        def hook(L: int, q: np.ndarray, k: np.ndarray, v: np.ndarray, P: np.ndarray,
                 quant=quant, rows=rows) -> None:
            for h in range(k.shape[0]):
                kh = quant(k[h])
                delta_k = kh - k[h]
                per_value = float(np.abs(delta_k).max())
                score = q[h] @ k[h].T / np.sqrt(k.shape[2])
                score_hat = q[h] @ kh.T / np.sqrt(k.shape[2])
                delta = score_hat - score
                mask = np.triu(np.full((k[h].shape[0],) * 2, -np.inf), k=1)
                s = score + mask
                s_hat = score_hat + mask
                w = np.exp(s_hat - s_hat.max(-1, keepdims=True))
                p_hat = w / w.sum(-1, keepdims=True)
                p = P[h]
                kl = np.sum(np.where(p > 0, p * np.log(np.maximum(p, 1e-300)
                                                       / np.maximum(p_hat, 1e-300)), 0.0), axis=-1)
                d_row = np.abs(p_hat - p).sum(-1)
                eps = np.abs(delta).max(-1)
                # coherent bound: sum_i |q . dk_i| / sqrt(d), i.e. the worst |delta_i|
                coherent = np.abs(delta).sum(-1)
                rows["eps"].append(eps)
                rows["E"].append(coherent)
                rows["D"].append(d_row)
                rows["kl"].append(kl)
                rows["per_value"].append(np.full(eps.size, per_value))
                rows["stated"].append(np.full(eps.size, stated_of(k[h])))

        model.forward(ids, want_attention=True, layer_hook=hook)
        eps = np.concatenate(rows["eps"])
        big_e = np.concatenate(rows["E"])
        d_row = np.concatenate(rows["D"])
        kl = np.concatenate(rows["kl"])
        per_value = np.concatenate(rows["per_value"])
        stated = np.concatenate(rows["stated"])

        pinsker_violations = int(np.sum(kl < 0.5 * d_row ** 2 * (1 - 1e-9)))
        shift_violations = int(np.sum(kl > 2 * eps * (1 + 1e-9) + 1e-15))
        state["stores"][name] = {
            "rows": int(kl.size),
            "worst_kl": float(kl.max()),
            "mean_kl": float(kl.mean()),
            "worst_row_l1": float(d_row.max()),
            "worst_eps": float(eps.max()),
            "worst_coherent_E": float(big_e.max()),
            "per_value_bound_max": float(per_value.max()),
            "stated_bound_max": float(stated.max()),
            "pinsker_violations": pinsker_violations,
            "shift_violations": shift_violations,
            "pinsker_slack_median": float(np.median(kl / np.maximum(0.5 * d_row ** 2, 1e-300))),
            "pinsker_ratio_min": float(np.min(kl / np.maximum(0.5 * d_row ** 2, 1e-300))),
            "pinsker_ratio_p10": float(np.percentile(kl / np.maximum(0.5 * d_row ** 2, 1e-300), 10)),
            "shift_slack_median": float(np.median(2 * eps / np.maximum(kl, 1e-300))),
            "spearman_kl_vs_eps": spearman(np.log(np.maximum(kl, 1e-12)), np.log(np.maximum(eps, 1e-12))),
            "spearman_kl_vs_E": spearman(np.log(np.maximum(kl, 1e-12)), np.log(np.maximum(big_e, 1e-12))),
            "spearman_kl_vs_per_value": spearman(np.log(np.maximum(kl, 1e-12)),
                                                 np.log(np.maximum(per_value, 1e-12))),
            "coherent_over_eps_median": float(np.median(big_e / np.maximum(eps, 1e-300))),
        }
        np.savez(RESULTS / f"rows_{name.replace(' ', '_')}.npz", eps=eps, E=big_e, D=d_row,
                 kl=kl, per_value=per_value, stated=stated)
        s = state["stores"][name]
        print(f"  {name:12s} rows {s['rows']:6d} worst KL {s['worst_kl']:.3e} "
              f"eps {s['worst_eps']:.3e} E {s['worst_coherent_E']:.3e} "
              f"per-value {s['per_value_bound_max']:.3e}", flush=True)
        print(f"               pinsker violations {pinsker_violations} "
              f"shift violations {shift_violations} "
              f"spearman(KL,eps) {s['spearman_kl_vs_eps']:.3f} "
              f"spearman(KL,E) {s['spearman_kl_vs_E']:.3f} "
              f"spearman(KL,per-value) {s['spearman_kl_vs_per_value']:.3f}", flush=True)

    a, b = state["stores"]["int8"], state["stores"]["flat 8 bits"]
    state["comparison"] = {
        "per_value_ratio_int8_over_flat": a["per_value_bound_max"] / b["per_value_bound_max"],
        "eps_ratio_int8_over_flat": a["worst_eps"] / b["worst_eps"],
        "E_ratio_int8_over_flat": a["worst_coherent_E"] / b["worst_coherent_E"],
        "kl_ratio_int8_over_flat": a["worst_kl"] / b["worst_kl"],
        "ranking_reversed_by_stated_bound": bool(
            (a["stated_bound_max"] < b["stated_bound_max"])
            != (a["worst_kl"] < b["worst_kl"])),
        "stated_ratio_int8_over_flat": a["stated_bound_max"] / b["stated_bound_max"],
        "stated_over_actual_int8": a["stated_bound_max"] / a["per_value_bound_max"],
        "stated_over_actual_flat": b["stated_bound_max"] / b["per_value_bound_max"],
    }
    (RESULTS / "metric.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(json.dumps(state["comparison"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
