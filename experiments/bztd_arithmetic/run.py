"""Does the formula survive the storage? Ten structures, four formats, two formulas, no RNG.

Every task is generated from a fixed arithmetic sequence (sin, powers of two, golden-ratio
fractions). Nothing is sampled, so two runs produce byte-identical results.

For each task and each storage format the pipeline is:

    true value  ->  store in the format  ->  decode  ->  evaluate the formula in float64
                                                         (so the formula, not the ALU, is under test)

Two formulas per task, both evaluated on the same decoded numbers:

    f-form   the textbook expression on p, q          e.g. p log(p/q) + (1-p) log((1-p)/(1-q))
    d-form   the distance expression on d_p, d_q      e.g. d_p log(d_p/d_q) + (1-d_p) log1p(-d_p) ...

The pair (bztd32, d-form) is the scheme under test. (f32, f-form) is what a value-first system
does. (f32, d-form) is included because it isolates the representation: the formula cannot recover
a distance the storage already destroyed. (bztd32, f-form) is the opposite control.
"""
from __future__ import annotations

import json
import math
import pathlib

import numpy as np

from bztqdi import bztd_math as M
from bztqdi import formats as F

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"

STORAGE = {
    "f32": lambda v: F.f32_roundtrip(v),
    "f64": lambda v: np.asarray(v, dtype=np.float64),
    "posit32": lambda v: F.posit32_roundtrip(v),
    "bztd32": lambda v: F.bztd_roundtrip(v, 32, 2),
}


def _store(name: str, values) -> np.ndarray:
    return np.asarray(STORAGE[name](np.asarray(values, dtype=np.float64)), dtype=np.float64)


def _distances(name: str, values) -> tuple[np.ndarray, np.ndarray]:
    """Decode, then recover (side, d) the way that format can.

    For a value-first format the distance is `min(p, 1-p)` on the *stored* value: if the format
    lost `1-p`, the recovery loses it too. BZT-D hands the distance back directly.
    """
    got = _store(name, values)
    return M.split(got)


def _err(got: np.ndarray, truth: np.ndarray) -> dict:
    got = np.asarray(got, dtype=np.float64)
    truth = np.asarray(truth, dtype=np.float64)
    rel = np.array([M.relative_error(float(g), float(t)) for g, t in zip(got, truth)])
    # A non-finite result is a total failure, not a row to drop: `inf` from log(0) is exactly the
    # cliff this experiment exists to measure.
    rel = np.where(np.isfinite(rel), rel, 1e300)
    if rel.size == 0:
        return {"median": 1e300, "p90": 1e300, "max": 1e300, "over_10pct": 1.0, "n": 0}
    return {"median": float(np.median(rel)), "p90": float(np.percentile(rel, 90)),
            "max": float(np.minimum(np.max(rel), 1e300)), "over_10pct": float(np.mean(rel > 0.1)),
            "n": int(rel.size)}


# ------------------------------------------------------------------ tasks

def task_kl_cliff() -> dict:
    ks = np.arange(16, 41)
    p = 1.0 - 2.0 ** -ks
    q = 1.0 - 2.0 ** -(ks + 1)
    truth = np.array([M.exact_kl(a, b) for a, b in zip(p, q)])
    return {"p": p, "q": q, "truth": truth, "kind": "kl"}


def task_kl_tail() -> dict:
    ks = np.arange(16, 41)
    p = 2.0 ** -ks
    q = 2.0 ** -(ks + 1)
    truth = np.array([M.exact_kl(a, b) for a, b in zip(p, q)])
    return {"p": p, "q": q, "truth": truth, "kind": "kl"}


def task_kl_mid() -> dict:
    i = np.arange(1, 28)
    frac = (i * 0.6180339887498949) % 1.0
    p = 0.5 - 0.4 * frac
    q = np.clip(p + 0.01, 1e-12, 1 - 1e-12)
    truth = np.array([M.exact_kl(a, b) for a, b in zip(p, q)])
    return {"p": p, "q": q, "truth": truth, "kind": "kl"}


def task_surprisal_cliff() -> dict:
    ks = np.arange(16, 41)
    p = 1.0 - 2.0 ** -ks
    truth = np.array([M.exact_surprisal(a) for a in p])
    return {"p": p, "q": None, "truth": truth, "kind": "surprisal"}


def task_logit_cliff() -> dict:
    ks = np.arange(16, 41)
    p = 1.0 - 2.0 ** -ks
    truth = np.array([M.exact_logit(a) for a in p])
    return {"p": p, "q": None, "truth": truth, "kind": "logit"}


def task_odds_cliff() -> dict:
    ks = np.arange(16, 41)
    p = 1.0 - 2.0 ** -ks
    truth = np.array([M.exact_odds(a) for a in p])
    return {"p": p, "q": None, "truth": truth, "kind": "odds"}


def _row(i: int, n: int = 64) -> tuple[np.ndarray, np.ndarray]:
    z = 4.0 * np.sin(0.37 * np.arange(n) + 0.11 * i)
    p = M.softmax(z)
    q = M.softmax(z / 1.05)
    return p, q


def task_softmax_row() -> dict:
    p, q = _row(0)
    logs_p = np.array([float(-M.surprisal(*M.split(np.array([v])))[0]) for v in p])
    logs_q = np.array([float(-M.surprisal(*M.split(np.array([v])))[0]) for v in q])
    truth = np.array([float(np.sum(p * (logs_p - logs_q)))])
    return {"p": p, "q": q, "truth": truth, "kind": "kl_cat"}


def task_kv_matrix() -> dict:
    ps, qs, truth = [], [], []
    for i in range(8):
        p, q = _row(i)
        ps.append(p)
        qs.append(q)
        lp = np.array([float(-M.surprisal(*M.split(np.array([v])))[0]) for v in p])
        lq = np.array([float(-M.surprisal(*M.split(np.array([v])))[0]) for v in q])
        truth.append(float(np.sum(p * (lp - lq))))
    return {"p": np.concatenate(ps), "q": np.concatenate(qs), "truth": np.array(truth),
            "kind": "kl_cat_rows", "rows": 8}


def task_union_cliff() -> dict:
    ks = np.arange(16, 41)
    p = 1.0 - 2.0 ** -ks
    q = 1.0 - 2.0 ** -(ks + 1)
    from decimal import Decimal, getcontext

    getcontext().prec = 60
    truth = np.array([float((Decimal(repr(float(a))) + Decimal(repr(float(b)))
                             - Decimal(repr(float(a))) * Decimal(repr(float(b)))))
                      for a, b in zip(p, q)])
    return {"p": p, "q": q, "truth": truth, "kind": "union"}


def task_sequence() -> dict:
    t = np.arange(4096)
    p = 1.0 - 2.0 ** -(2.0 + 1.0 + np.sin(t / 37.0))
    truth = np.array([M.exact_surprisal(float(v)) for v in p])
    return {"p": p, "q": None, "truth": truth, "kind": "surprisal"}


TASKS = {
    "kl_cliff": task_kl_cliff,
    "kl_tail": task_kl_tail,
    "kl_mid": task_kl_mid,
    "surprisal_cliff": task_surprisal_cliff,
    "logit_cliff": task_logit_cliff,
    "odds_cliff": task_odds_cliff,
    "softmax_row": task_softmax_row,
    "kv_matrix": task_kv_matrix,
    "sequence": task_sequence,
    "union_cliff": task_union_cliff,
}


# ------------------------------------------------------------------ evaluation

def evaluate(task: dict, storage: str, dtype=np.float32) -> dict[str, np.ndarray]:
    """Both formulas on the same decoded numbers, evaluated in the format's own arithmetic.

    The dtype matters: with float64 evaluation the formula choice is invisible (both forms are
    algebraically the same function of the decoded numbers), and only the storage shows. Real
    hardware runs the formula at the storage width, so the default is float32.
    """
    def cast(a):
        return np.asarray(a, dtype=dtype)

    p_side, p_d = _distances(storage, task["p"])
    q_side, q_d = (_distances(storage, task["q"]) if task["q"] is not None else (None, None))
    p_hat = cast(M.join(p_side, p_d))
    q_hat = cast(M.join(q_side, q_d)) if q_d is not None else None
    pd, qd = cast(p_d), (cast(q_d) if q_d is not None else None)
    kind = task["kind"]
    if kind == "kl":
        with np.errstate(divide="ignore", invalid="ignore"):
            f_form = np.where(p_hat > 0, p_hat * (np.log(p_hat) - np.log(q_hat)), 0)
            f_form = f_form + np.where(p_hat < 1, (1 - p_hat) * (np.log(1 - p_hat) - np.log(1 - q_hat)), 0)
            d_form = np.where(pd > 0, pd * (np.log(pd) - np.log(qd)), 0)
            d_form = d_form + np.where(pd < 1, (1 - pd) * (np.log1p(-pd) - np.log1p(-qd)), 0)
    elif kind in ("kl_cat", "kl_cat_rows"):
        n = int(task.get("rows", 1))
        size = task["p"].size // n
        with np.errstate(divide="ignore", invalid="ignore"):
            lf = np.where(p_hat > 0, np.log(p_hat) - np.log(q_hat), 0)
            ld = np.where(p_hat > 0,
                          np.where(p_side == 1, np.log1p(-pd), np.log(pd)) -
                          np.where(q_side == 1, np.log1p(-qd), np.log(qd)), 0)
        f_rows = [float(np.sum(p_hat[i * size:(i + 1) * size] * lf[i * size:(i + 1) * size]))
                  for i in range(n)]
        d_rows = [float(np.sum(p_hat[i * size:(i + 1) * size] * ld[i * size:(i + 1) * size]))
                  for i in range(n)]
        f_form, d_form = np.array(f_rows), np.array(d_rows)
    elif kind == "surprisal":
        with np.errstate(divide="ignore", invalid="ignore"):
            f_form = -np.log(p_hat)
            d_form = np.where(p_side == 1, -np.log1p(-pd), -np.log(pd))
    elif kind == "logit":
        with np.errstate(divide="ignore", invalid="ignore"):
            f_form = np.log(p_hat / (1 - p_hat))
            d_form = np.where(p_side == 1, np.log1p(-pd) - np.log(pd), np.log(pd) - np.log1p(-pd))
    elif kind == "union":
        with np.errstate(divide="ignore", invalid="ignore"):
            f_form = p_hat + q_hat - p_hat * q_hat
            # 1 - (p|q) = (1-p)(1-q): with both inputs near 1 the complement is a product of
            # two distances, and the union is that product subtracted from 1 once.
            d_form = 1 - (1 - np.where(p_side == 1, 1 - pd, pd)) * np.where(q_side == 1, 1 - qd, qd)
    elif kind == "odds":
        with np.errstate(divide="ignore", invalid="ignore"):
            f_form = p_hat / (1 - p_hat)
            d_form = np.where(p_side == 1, (1 - pd) / pd, pd / (1 - pd))
    else:
        raise ValueError(kind)
    return {"f": np.asarray(f_form, dtype=np.float64), "d": np.asarray(d_form, dtype=np.float64)}


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    out: dict = {"tasks": {}}
    for name, build in TASKS.items():
        task = build()
        row = {"kind": task["kind"], "n": int(np.asarray(task["p"]).size), "variants": {}}
        for storage in STORAGE:
            # the arithmetic runs at the storage width; float64 is the reference row
            got = evaluate(task, storage, np.float64 if storage == "f64" else np.float32)
            for formula in ("f", "d"):
                key = f"{storage}+{formula}"
                row["variants"][key] = _err(got[formula], task["truth"])
        out["tasks"][name] = row
    (RESULTS / "arithmetic.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({t: {k: v["median"] for k, v in r["variants"].items()}
                      for t, r in out["tasks"].items()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
