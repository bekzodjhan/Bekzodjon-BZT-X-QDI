"""Does the corrected bound order the stores the way the KL does? 73 728 real attention rows.

The key stores are the objects `experiments/kv_squeeze/bound.py` measures; the row stores quantise
the attention row itself, because the KL lives on the row:

    int8 keys      amax/254 per channel                 absolute, data-dependent
    flat 8 / 7     tol * span(block), tolerance kept    absolute, data-dependent
    bztd8 rows     posit of d = 1 - p, 8 bits           relative, data-independent
    bztd16 rows    posit of d = 1 - p, 16 bits          relative, data-independent

For every row: the measured KL, the leading term of the Bekzodjon bound `sum delta^2/(2(1-d))`,
the strict bound `sum delta^2/(1-d)`, and the absolute per-value bound the store can state.
Then: which of them ranks the stores in the same order as the truth.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from bztqdi import distance_bound as B
from bztqdi import formats as F
from bztqdi import flat
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import long_text
from experiments.kv_squeeze.bound import calibrate_tol, flat_bound, int8_bound, int8_roundtrip

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
T = 512
BLOCK = 192


def bztd_rows(bits: int, es: int):
    def store(p: np.ndarray) -> np.ndarray:
        flat_p = np.clip(p, 0.0, 1.0).ravel()
        out = F.bztd_roundtrip(flat_p, bits, es).reshape(p.shape)
        s = out.sum(-1, keepdims=True)
        return np.where(s > 0, out / s, out)
    return store


def _ranks(values) -> list[int]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0] * len(values)
    for r, i in enumerate(order):
        out[i] = r
    return out


def _entry(kl: np.ndarray, pred: np.ndarray, strict: np.ndarray, holds,
           gross=None, dom=None) -> dict:
    live = kl > 0
    entry = {
        "rows": int(kl.size),
        "kl_mean": float(kl.mean()), "kl_p99": float(np.percentile(kl, 99)),
        "kl_max": float(kl.max()),
        "pred_mean": float(pred.mean()), "pred_p99": float(np.percentile(pred, 99)),
        "pred_max": float(pred.max()),
        "strict_max": float(strict.max()),
        "strict_holds": bool(all(holds)),
        "tightness_median": float(np.median(pred[live] / kl[live])) if live.any() else 1.0,
        "rank_corr": float(np.corrcoef(_ranks(list(pred)), _ranks(list(kl)))[0, 1]),
        "hypothesis_share": float(np.mean(np.asarray(holds))),
    }
    if gross is not None:
        entry["gross_mean"] = float(np.mean(gross))
        entry["rank_corr_gross"] = float(np.corrcoef(_ranks(list(gross)), _ranks(list(kl)))[0, 1])
    if dom is not None:
        entry["dominant_err_mean"] = float(np.mean(np.abs(dom)))
    return entry


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(long_text())[:T]
    cap = []
    model.forward(ids, capture_kv=cap, want_attention=False)
    all_k = [row[0] for row in cap]
    all_v = [row[1] for row in cap]
    tol8 = calibrate_tol(all_k + all_v, 8.0)
    tol7 = calibrate_tol(all_k + all_v, 7.0)
    print(f"flat tol: 8 bits {tol8:.3e}, 7 bits {tol7:.3e}", flush=True)

    key_stores = {
        "int8 keys": (int8_roundtrip, lambda k: int8_bound(k)),
        "flat 8 keys": (lambda k: flat.decode_matrix(flat.encode_matrix(k, tol8, block=BLOCK)),
                        lambda k: flat_bound(k, tol8)),
        "flat 7 keys": (lambda k: flat.decode_matrix(flat.encode_matrix(k, tol7, block=BLOCK)),
                        lambda k: flat_bound(k, tol7)),
    }
    row_stores = {"bztd8 rows": bztd_rows(8, 1), "bztd16 rows": bztd_rows(16, 1)}
    state: dict = {"tokens": T, "block": BLOCK, "tol_at_8_bits": tol8, "tol_at_7_bits": tol7,
                   "stores": {}}

    def run_key_store(name, quant, bound_of) -> None:
        kls, preds, stricts, holds, absb, gross, dom = [], [], [], [], [], [], []

        def hook(L, q, k, v, P):
            for h in range(k.shape[0]):
                kh = quant(k[h])
                absb.append(bound_of(k[h]))
                raw = q[h] @ kh.T / np.sqrt(k.shape[2])
                mask = np.triu(np.full((k[h].shape[0],) * 2, -np.inf), k=1)
                s_hat = raw + mask
                w = np.exp(s_hat - s_hat.max(-1, keepdims=True))
                p_hat = w / w.sum(-1, keepdims=True)
                p = P[h]
                kl = B.kl_categorical(p, p_hat)
                kls.append(kl)
                preds.append(B.leading_term(p, p_hat))
                stricts.append(B.strict_bound(p, p_hat))
                holds.append(B.bound_holds(p, p_hat, kl))
                gross.append(B.gross_error(p, p_hat))
                dom.append(B.dominant_error(p, p_hat))

        model.forward(ids, want_attention=True, layer_hook=hook)
        e = _entry(np.concatenate(kls), np.concatenate(preds), np.concatenate(stricts), holds,
                   np.concatenate(gross), np.concatenate(dom))
        e["stated_absolute_bound"] = float(max(absb))
        state["stores"][name] = e
        print(f"  {name:12s} kl {e['kl_mean']:.3e} (max {e['kl_max']:.3e})  pred "
              f"{e['pred_mean']:.3e} (max {e['pred_max']:.3e})  strict {e['strict_max']:.3e} "
              f"holds {e['strict_holds']}  rank-corr {e['rank_corr']:.4f}", flush=True)

    def run_row_store(name, quant) -> None:
        kls, preds, stricts, holds, gross, dom = [], [], [], [], [], []

        def hook(L, q, k, v, P):
            for h in range(k.shape[0]):
                p = P[h]
                p_hat = quant(p)
                kl = B.kl_categorical(p, p_hat)
                kls.append(kl)
                preds.append(B.leading_term(p, p_hat))
                stricts.append(B.strict_bound(p, p_hat))
                holds.append(B.bound_holds(p, p_hat, kl))
                gross.append(B.gross_error(p, p_hat))
                dom.append(B.dominant_error(p, p_hat))

        model.forward(ids, want_attention=True, layer_hook=hook)
        e = _entry(np.concatenate(kls), np.concatenate(preds), np.concatenate(stricts), holds,
                   np.concatenate(gross), np.concatenate(dom))
        state["stores"][name] = e
        print(f"  {name:12s} kl {e['kl_mean']:.3e}  pred {e['pred_mean']:.3e}  "
              f"gross {e.get('gross_mean', 0):.3e}  rc(lead) {e['rank_corr']:.3f}  "
              f"rc(gross) {e.get('rank_corr_gross', 0):.3f}", flush=True)

    for name, (quant, bound_of) in key_stores.items():
        run_key_store(name, quant, bound_of)
    for name, quant in row_stores.items():
        run_row_store(name, quant)

    order_kl = sorted(state["stores"], key=lambda n: state["stores"][n]["kl_mean"])
    order_pred = sorted(state["stores"], key=lambda n: state["stores"][n]["pred_mean"])
    state["order_by_measured_kl"] = order_kl
    state["order_by_predicted"] = order_pred
    state["order_agrees"] = order_kl == order_pred
    (RESULTS / "kv_bound.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    print("order by KL   :", order_kl)
    print("order by bound:", order_pred, "agree:", order_kl == order_pred)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
