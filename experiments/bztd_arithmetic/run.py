"""Does the formula survive the storage? Structures, formats, two formulas, no RNG.

The source of truth is the **exact distance**, not the value: every task is defined by rational
`d = min(p, 1-p)` (powers of two, or fractions with a 53-bit denominator) and by which side of 1/2
the probability sits on. Two reasons:

  1. `p = 1 - 2**-60` cannot be written in float64 at all, so a task that starts from `p` cannot
     even express the regime it is supposed to measure.
  2. The comparison must give both variants the same information. The value-first variant stores
     `p`, the distance-first variant stores `d`; the truth is computed from the exact rational at
     60 decimal digits.

Variants are (storage, formula):

    f32+f, posit32+f, f64+f        store the value, evaluate the textbook formula
    f32+d, posit32+d, f64+d        store the value, recover d = min(p, 1-p), evaluate the distance
                                   formula -- isolates the formula: it cannot recover what the
                                   storage already lost
    bztd32+f, bztd64+f             store the distance, materialise p = 1 - d, textbook formula
    bztd32+d, bztd64+d             store the distance, evaluate the distance formula  <- the scheme

Everything is deterministic: the inputs are `2**-k`, `sin`, golden-ratio fractions.
"""
from __future__ import annotations

import json
import pathlib
from decimal import Decimal, getcontext
from fractions import Fraction

import numpy as np

from bztqdi import formats as F

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
getcontext().prec = 60

STORE_VALUE = {
    "f32": lambda v: F.f32_roundtrip(v),
    "f64": lambda v: np.asarray(v, dtype=np.float64),
    "posit32": lambda v: F.posit32_roundtrip(v),
    "posit64": lambda v: F.posit_roundtrip(v, 64, 2),
}
# The distance is stored as a posit on d/2, which keeps it inside the [0, 0.5] domain of the codec.
STORE_DISTANCE = {
    "bztd32": lambda v: 2.0 * F.bztd_roundtrip(np.asarray(v, dtype=np.float64) / 2.0, 32, 2),
    "bztd64": lambda v: 2.0 * F.bztd_roundtrip(np.asarray(v, dtype=np.float64) / 2.0, 64, 2),
}


def _dec(fr) -> Decimal:
    return Decimal(fr.numerator) / Decimal(fr.denominator)


def _truth_kl(p, q) -> float:
    out = Decimal(0)
    if p > 0:
        out += _dec(p) * (_dec(p).ln() - _dec(q).ln())
    if p < 1:
        out += _dec(1 - p) * (_dec(1 - p).ln() - _dec(1 - q).ln())
    return float(out)


def _truth_ce(p, q) -> float:
    out = Decimal(0)
    if p > 0:
        out -= _dec(p) * _dec(q).ln()
    if p < 1:
        out -= _dec(1 - p) * _dec(1 - q).ln()
    return float(out)


def _truth_js(p, q) -> float:
    m = (p + q) / 2
    return 0.5 * (_truth_kl(p, m) + _truth_kl(q, m))


def _truth_unary(kind: str, p) -> float:
    if kind == "surprisal":
        return float(-_dec(p).ln())
    if kind == "logit":
        return float((_dec(p) / _dec(1 - p)).ln())
    if kind == "odds":
        return float(_dec(p) / _dec(1 - p))
    if kind == "logp":
        return float(_dec(p).ln())
    raise ValueError(kind)


def _cliff(ks, side: int = 1):
    ks = list(ks)
    d_p = np.array([Fraction(1, 2 ** int(k)) for k in ks], dtype=object)
    d_q = np.array([Fraction(1, 2 ** (int(k) + 1)) for k in ks], dtype=object)
    return d_p, d_q, np.full(len(ks), side, dtype=np.int8)


def task_kl_cliff() -> dict:
    d_p, d_q, side = _cliff(range(16, 41), 1)
    p = [Fraction(1) - v for v in d_p]
    q = [Fraction(1) - v for v in d_q]
    return {"d_p": d_p, "d_q": d_q, "side_p": side, "side_q": side,
            "truth": np.array([_truth_kl(a, b) for a, b in zip(p, q)]), "kind": "kl"}


def task_kl_tail() -> dict:
    d_p, d_q, side = _cliff(range(16, 41), 0)
    p = [Fraction(v) for v in d_p]
    q = [Fraction(v) for v in d_q]
    return {"d_p": d_p, "d_q": d_q, "side_p": side, "side_q": side,
            "truth": np.array([_truth_kl(a, b) for a, b in zip(p, q)]), "kind": "kl"}


def task_ce_cliff() -> dict:
    d_p, d_q, side = _cliff(range(16, 41), 1)
    p = [Fraction(1) - v for v in d_p]
    q = [Fraction(1) - v for v in d_q]
    return {"d_p": d_p, "d_q": d_q, "side_p": side, "side_q": side,
            "truth": np.array([_truth_ce(a, b) for a, b in zip(p, q)]), "kind": "ce"}


def task_js_cliff() -> dict:
    d_p, d_q, side = _cliff(range(16, 41), 1)
    p = [Fraction(1) - v for v in d_p]
    q = [Fraction(1) - v for v in d_q]
    return {"d_p": d_p, "d_q": d_q, "side_p": side, "side_q": side,
            "truth": np.array([_truth_js(a, b) for a, b in zip(p, q)]), "kind": "js"}


def task_surprisal_cliff() -> dict:
    d_p, _, side = _cliff(range(16, 41), 1)
    p = [Fraction(1) - v for v in d_p]
    return {"d_p": d_p, "d_q": None, "side_p": side, "side_q": None,
            "truth": np.array([_truth_unary("surprisal", v) for v in p]), "kind": "surprisal"}


def task_logit_cliff() -> dict:
    d_p, _, side = _cliff(range(16, 41), 1)
    p = [Fraction(1) - v for v in d_p]
    return {"d_p": d_p, "d_q": None, "side_p": side, "side_q": None,
            "truth": np.array([_truth_unary("logit", v) for v in p]), "kind": "logit"}


def task_odds_cliff() -> dict:
    d_p, _, side = _cliff(range(16, 41), 1)
    p = [Fraction(1) - v for v in d_p]
    return {"d_p": d_p, "d_q": None, "side_p": side, "side_q": None,
            "truth": np.array([_truth_unary("odds", v) for v in p]), "kind": "odds"}


def task_union_cliff() -> dict:
    d_p, d_q, side = _cliff(range(16, 41), 1)
    p = [Fraction(1) - v for v in d_p]
    q = [Fraction(1) - v for v in d_q]
    return {"d_p": d_p, "d_q": d_q, "side_p": side, "side_q": side,
            "truth": np.array([float(_dec(a) + _dec(b) - _dec(a) * _dec(b)) for a, b in zip(p, q)]),
            "kind": "union"}


def task_kl_mid() -> dict:
    i = np.arange(1, 28)
    frac = (i * 0.6180339887498949) % 1.0
    d = [Fraction(float(0.5 - 0.4 * v)).limit_denominator(2 ** 52) for v in frac]
    side = np.array([1 if j % 2 else 0 for j in range(len(d))], dtype=np.int8)
    p = [(Fraction(1) - v) if s == 1 else v for v, s in zip(d, side)]
    q = [min(v + Fraction(1, 100), Fraction(99, 100)) for v in p]
    d_q = [min(v, 1 - v) for v in q]
    side_q = np.array([1 if v > Fraction(1, 2) else 0 for v in q], dtype=np.int8)
    return {"d_p": np.array(d, dtype=object), "d_q": np.array(d_q, dtype=object),
            "side_p": side, "side_q": side_q,
            "truth": np.array([_truth_kl(a, b) for a, b in zip(p, q)]), "kind": "kl"}


def _row(i: int, n: int = 64) -> np.ndarray:
    z = 4.0 * np.sin(0.37 * np.arange(n) + 0.11 * i)
    e = np.exp(z - np.max(z))
    return e / e.sum()


def task_softmax_row() -> dict:
    p, q = _row(0), _row(1)
    return {"values_p": p, "values_q": q,
            "truth": np.array([float(np.sum(p * (np.log(p) - np.log(q))))]), "kind": "kl_cat"}


def task_kv_matrix() -> dict:
    ps, qs, truth = [], [], []
    for i in range(8):
        p, q = _row(i), _row(i + 1)
        ps.append(p)
        qs.append(q)
        truth.append(float(np.sum(p * (np.log(p) - np.log(q)))))
    return {"values_p": np.concatenate(ps), "values_q": np.concatenate(qs),
            "truth": np.array(truth), "kind": "kl_cat_rows", "rows": 8}


def task_sequence() -> dict:
    t = np.arange(4096)
    p = 1.0 - 2.0 ** -(3.0 + np.sin(t / 37.0))
    return {"values_p": p, "values_q": None,
            "truth": np.array([_truth_unary("surprisal", Fraction(float(v))) for v in p]),
            "kind": "surprisal"}


def task_attention_margin() -> dict:
    """The top-class log-probability for logit margins 0..120: the softmax-loss quantity."""
    margins = np.arange(0.0, 121.0, 4.0)
    d = [Fraction(float(np.exp(-m))).limit_denominator(2 ** 60) for m in margins]
    d = [v if v < Fraction(1, 2) else Fraction(1, 2) for v in d]
    p = [1 - v for v in d]
    return {"d_p": np.array(d, dtype=object), "d_q": None,
            "side_p": np.ones(len(d), dtype=np.int8), "side_q": None,
            "truth": np.array([_truth_unary("logp", v) for v in p]), "kind": "logp"}


def task_kl64() -> dict:
    d_p, d_q, side = _cliff(range(20, 61), 1)
    p = [Fraction(1) - v for v in d_p]
    q = [Fraction(1) - v for v in d_q]
    return {"d_p": d_p, "d_q": d_q, "side_p": side, "side_q": side,
            "truth": np.array([_truth_kl(a, b) for a, b in zip(p, q)]), "kind": "kl",
            "width": 64}


TASKS = {
    "kl_cliff": task_kl_cliff,
    "kl_tail": task_kl_tail,
    "ce_cliff": task_ce_cliff,
    "js_cliff": task_js_cliff,
    "surprisal_cliff": task_surprisal_cliff,
    "logit_cliff": task_logit_cliff,
    "odds_cliff": task_odds_cliff,
    "union_cliff": task_union_cliff,
    "kl_mid": task_kl_mid,
    "softmax_row": task_softmax_row,
    "kv_matrix": task_kv_matrix,
    "sequence": task_sequence,
    "attention_margin": task_attention_margin,
    "kl64": task_kl64,
}


def _err(got, truth) -> dict:
    got = np.asarray(got, dtype=np.float64)
    truth = np.asarray(truth, dtype=np.float64)
    rel = np.array([abs(g - t) / abs(t) if t != 0 else abs(g) for g, t in zip(got, truth)])
    rel = np.where(np.isfinite(rel), rel, 1e300)
    return {"median": float(np.median(rel)), "p90": float(np.percentile(rel, 90)),
            "max": float(np.minimum(np.max(rel), 1e300)),
            "over_10pct": float(np.mean(rel > 0.1)), "n": int(rel.size)}


def _split(values):
    a = np.asarray(values, dtype=np.float64)
    side = (a > 0.5).astype(np.int8)
    return side, np.where(side == 1, 1.0 - a, a)


def _side_d(task: dict, which: str):
    """(side, exact d) for p or q, from either the rational task or a plain value array."""
    key = f"values_{which}"
    if key in task:
        return _split(np.asarray(task[key], dtype=np.float64))
    d = np.array([float(v) for v in task[f"d_{which}"]], dtype=np.float64)
    return np.asarray(task[f"side_{which}"], dtype=np.int8), d


def _used(task: dict, storage: str, which: str, dtype):
    side, d_exact = _side_d(task, which)
    if storage in STORE_DISTANCE:
        d_used = STORE_DISTANCE[storage](d_exact)
        p_used = np.where(side == 1, 1.0 - d_used, d_used)
    else:
        p_used = STORE_VALUE[storage](np.where(side == 1, 1.0 - d_exact, d_exact))
        d_used = np.minimum(p_used, 1.0 - p_used)
    return np.asarray(p_used, dtype=dtype), np.asarray(d_used, dtype=dtype), side


def evaluate(task: dict, storage: str, formula: str, dtype) -> np.ndarray:
    p_used, d_used, side = _used(task, storage, "p", dtype)
    q_p, q_d, q_side = (None, None, None)
    if task.get("d_q") is not None or task.get("values_q") is not None:
        q_p, q_d, q_side = _used(task, storage, "q", dtype)
    kind = task["kind"]
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        if kind == "kl":
            if formula == "f":
                a = np.where(p_used > 0, p_used * (np.log(p_used) - np.log(q_p)), 0)
                b = np.where(p_used < 1,
                             (1 - p_used) * (np.log(1 - p_used) - np.log(1 - q_p)), 0)
                return a + b
            small = np.where(d_used > 0, d_used * (np.log(d_used) - np.log(q_d)), 0)
            large = np.where(d_used < 1,
                             (1 - d_used) * (np.log1p(-d_used) - np.log1p(-q_d)), 0)
            return small + large
        if kind == "ce":
            if formula == "f":
                return -(np.where(p_used > 0, p_used * np.log(q_p), 0)
                         + np.where(p_used < 1, (1 - p_used) * np.log(1 - q_p), 0))
            log_q = np.where(q_side == 1, np.log1p(-q_d), np.log(q_d))
            log_1mq = np.where(q_side == 1, np.log(q_d), np.log1p(-q_d))
            w_q = np.where(side == 1, 1 - d_used, d_used)
            w_1mq = np.where(side == 1, d_used, 1 - d_used)
            return -(w_q * log_q + w_1mq * log_1mq)
        if kind == "js":
            if formula == "f":
                m = 0.5 * (p_used + q_p)
                kl = lambda x, y: (np.where(x > 0, x * (np.log(x) - np.log(y)), 0)
                                   + np.where(x < 1, (1 - x) * (np.log(1 - x) - np.log(1 - y)), 0))
                return 0.5 * kl(p_used, m) + 0.5 * kl(q_p, m)
            md = 0.5 * (d_used + q_d)
            kl_d = lambda x, y: (np.where(x > 0, x * (np.log(x) - np.log(y)), 0)
                                 + np.where(x < 1, (1 - x) * (np.log1p(-x) - np.log1p(-y)), 0))
            return 0.5 * kl_d(d_used, md) + 0.5 * kl_d(q_d, md)
        if kind in ("kl_cat", "kl_cat_rows"):
            n = int(task.get("rows", 1))
            size = np.asarray(task["values_p"]).size // n
            if formula == "f":
                lp = np.where(p_used > 0, np.log(p_used) - np.log(q_p), 0)
            else:
                lp = np.where(p_used > 0,
                              np.where(side == 1, np.log1p(-d_used), np.log(d_used)) -
                              np.where(q_side == 1, np.log1p(-q_d), np.log(q_d)), 0)
            return np.array([float(np.sum(p_used[i * size:(i + 1) * size] * lp[i * size:(i + 1) * size]))
                             for i in range(n)])
        if kind == "surprisal":
            return -np.log(p_used) if formula == "f" else np.where(
                side == 1, -np.log1p(-d_used), -np.log(d_used))
        if kind == "logp":
            return np.log(p_used) if formula == "f" else np.where(
                side == 1, np.log1p(-d_used), np.log(d_used))
        if kind == "logit":
            if formula == "f":
                return np.log(p_used / (1 - p_used))
            return np.log(np.where(side == 1, (1 - d_used) / d_used, d_used / (1 - d_used)))
        if kind == "odds":
            if formula == "f":
                return p_used / (1 - p_used)
            return np.where(side == 1, (1 - d_used) / d_used, d_used / (1 - d_used))
        if kind == "union":
            if formula == "f":
                return p_used + q_p - p_used * q_p
            return 1 - (1 - np.where(side == 1, 1 - d_used, d_used)) * np.where(
                q_side == 1, 1 - q_d, q_d)
    raise ValueError(kind)


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    out: dict = {"tasks": {}}
    for name, build in TASKS.items():
        task = build()
        width = task.get("width", 32)
        value_stores = ("f32", "posit32", "f64") if width == 32 else ("f64", "posit64")
        dist_stores = ("bztd32",) if width == 32 else ("bztd64",)
        dtype = np.float32 if width == 32 else np.float64
        row = {"kind": task["kind"], "n": int(len(task["truth"])), "width": width,
               "variants": {}}
        for storage in value_stores + dist_stores:
            store_dtype = np.float64 if storage in ("f64", "posit64") else dtype
            for formula in ("f", "d"):
                got = evaluate(task, storage, formula, store_dtype)
                row["variants"][f"{storage}+{formula}"] = _err(got, task["truth"])
        out["tasks"][name] = row
    (RESULTS / "arithmetic.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    for t, r in out["tasks"].items():
        line = "  ".join(f"{k}={v['median']:.1e}/{v['over_10pct']:.0%}"
                         for k, v in r["variants"].items())
        print(f"{t:18} {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
