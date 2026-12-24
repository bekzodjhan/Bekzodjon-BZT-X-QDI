"""GPT-2 124M in numpy: enough of it to measure what attention stores.

The weights are the published `gpt2` checkpoint (`data/gpt2/model.safetensors`, 548 MB, not
committed). The forward pass is written here so that the attention probabilities can be
handed to a storage format *inside* the model and the logits compared afterwards -- that is
the only way to ask "does 4-byte storage change what the model says?".

Nothing here is trained, tuned or approximated: it is the reference architecture
(12 layers, 12 heads, 768 embedding, GELU, LayerNorm, weight-tied LM head).
"""
from __future__ import annotations

import functools
import json
import pathlib
import struct

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data" / "gpt2"


# ------------------------------------------------------------------ weights

def safetensors_load(path: pathlib.Path) -> dict[str, np.ndarray]:
    """Minimal safetensors reader: 8-byte header length, JSON header, raw buffer."""
    with path.open("rb") as fh:
        (n,) = struct.unpack("<Q", fh.read(8))
        header = json.loads(fh.read(n))
        blob = fh.read()
    out = {}
    for name, info in header.items():
        if name == "__metadata__":
            continue
        begin, end = info["data_offsets"]
        dtype = {"F32": "<f4", "F16": "<f2", "I32": "<i4"}[info["dtype"]]
        out[name] = np.frombuffer(blob[begin:end], dtype=dtype).reshape(info["shape"]).astype(np.float64)
    return out


def weights(path: pathlib.Path | None = None) -> dict[str, np.ndarray]:
    return safetensors_load(path or DATA / "model.safetensors")


# ------------------------------------------------------------------ tokenizer

@functools.lru_cache(maxsize=1)
def _byte_encoder() -> dict[int, str]:
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) \
        + list(range(ord("®"), ord("ÿ") + 1))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return {b: chr(c) for b, c in zip(bs, cs)}


class Tokenizer:
    """Byte-level BPE, the published GPT-2 vocabulary and merges."""

    def __init__(self, vocab_path: pathlib.Path | None = None, merges_path: pathlib.Path | None = None):
        vocab_path = vocab_path or DATA / "vocab.json"
        merges_path = merges_path or DATA / "merges.txt"
        self.encoder = json.loads(vocab_path.read_text(encoding="utf-8"))
        lines = merges_path.read_text(encoding="utf-8").split("\n")[1:]
        self.bpe_ranks = {tuple(line.split()): i for i, line in enumerate(lines)
                          if line and len(line.split()) == 2}
        self.byte_encoder = _byte_encoder()
        self.cache: dict[str, str] = {}

    def _bpe(self, token: str) -> list[str]:
        if token in self.cache:
            return self.cache[token]
        word = tuple(token)
        while len(word) > 1:
            pairs = list(zip(word, word[1:]))
            ranked = [(self.bpe_ranks[p], p) for p in pairs if p in self.bpe_ranks]
            if not ranked:
                break
            _, (first, second) = min(ranked)
            merged, i = [], 0
            while i < len(word):
                if i < len(word) - 1 and word[i] == first and word[i + 1] == second:
                    merged.append(first + second)
                    i += 2
                else:
                    merged.append(word[i])
                    i += 1
            word = tuple(merged)
        self.cache[token] = list(word)
        return self.cache[token]

    def encode(self, text: str) -> list[int]:
        import re
        pattern = r"'s|'t|'re|'ve|'m|'ll|'d| ?[A-Za-z]+| ?[0-9]+| ?[^\sA-Za-z0-9]+|\s+(?!\S)|\s+"
        ids = []
        for chunk in re.findall(pattern, text):
            piece = "".join(self.byte_encoder[b] for b in chunk.encode("utf-8"))
            ids.extend(self.encoder[t] for t in self._bpe(piece))
        return ids

    def decode(self, ids: list[int]) -> str:
        inv = {v: k for k, v in self.encoder.items()}
        inv_bytes = {v: k for k, v in self.byte_encoder.items()}
        text = "".join(inv[i] for i in ids)
        return bytes(inv_bytes[c] for c in text).decode("utf-8", errors="replace")


# ------------------------------------------------------------------ model

def layer_norm(x: np.ndarray, g: np.ndarray, b: np.ndarray, eps: float = 1e-5) -> np.ndarray:
    mu = x.mean(-1, keepdims=True)
    var = x.var(-1, keepdims=True)
    return (x - mu) / np.sqrt(var + eps) * g + b


def gelu(x: np.ndarray) -> np.ndarray:
    return 0.5 * x * (1.0 + np.tanh(0.7978845608028654 * (x + 0.044715 * x ** 3)))


class GPT2:
    def __init__(self, w: dict[str, np.ndarray] | None = None):
        self.w = w if w is not None else weights()
        self.n_layer = sum(1 for k in self.w if k.endswith(".attn.c_attn.weight")) 
        self.n_head = 12
        self.n_embd = self.w["wte.weight"].shape[1]

    def _ln(self, name: str, x: np.ndarray) -> np.ndarray:
        return layer_norm(x, self.w[f"h.{name}"][0] if False else self.w[name.split("|")[0] + ".weight"],
                          self.w[name.split("|")[0] + ".bias"])

    def forward(self, ids: list[int], store=None, want_attention: bool = False,
                kv_store=None, capture_kv=None, capture_q=None, layer_hook=None):
        """Run the model.

        `store(p, layer, head) -> p_hat`     is applied to every attention map,
        `kv_store(k, v, layer) -> (k_hat, v_hat)`  is applied to the keys and values before
        they are used (and is what a quantised KV cache does),
        `capture_kv` collects the exact (k, v) of every layer for offline measurement.
        """
        x = self.w["wte.weight"][ids] + self.w["wpe.weight"][:len(ids)]
        T = len(ids)
        attn_maps = []
        for L in range(self.n_layer):
            p = f"h.{L}."
            h = layer_norm(x, self.w[p + "ln_1.weight"], self.w[p + "ln_1.bias"])
            qkv = h @ self.w[p + "attn.c_attn.weight"] + self.w[p + "attn.c_attn.bias"]
            q, k, v = np.split(qkv, 3, axis=-1)
            # (T, 3C) -> heads: reshaped as (T, n_head, head_dim) per tensor
            shape = (T, self.n_head, self.n_embd // self.n_head)
            q, k, v = (t.reshape(shape).transpose(1, 0, 2) for t in (q, k, v))
            if capture_kv is not None:
                capture_kv.append((k.copy(), v.copy()))
            if capture_q is not None:
                capture_q.append(q.copy())
            # a quantised cache is used *instead of* the exact one: this call must happen before
            # the scores are formed, or the keys would be paid for but never used (v0.5 - v0.8 bug)
            if kv_store is not None:
                k, v = kv_store(k, v, L)
            scores = q @ k.transpose(0, 2, 1) / np.sqrt(shape[-1])
            # causal mask
            mask = np.triu(np.full((T, T), -np.inf), k=1)
            scores = scores + mask
            probs = np.exp(scores - scores.max(-1, keepdims=True))
            probs /= probs.sum(-1, keepdims=True)
            if want_attention:
                attn_maps.append(probs.copy())
            if layer_hook is not None:
                layer_hook(L, q, k, v, probs)
            if store is not None:
                probs = np.stack([store(probs[i], L, i) for i in range(self.n_head)])
            out = (probs @ v).transpose(1, 0, 2).reshape(T, self.n_embd)
            x = x + out @ self.w[p + "attn.c_proj.weight"] + self.w[p + "attn.c_proj.bias"]
            h = layer_norm(x, self.w[p + "ln_2.weight"], self.w[p + "ln_2.bias"])
            h = gelu(h @ self.w[p + "mlp.c_fc.weight"] + self.w[p + "mlp.c_fc.bias"])
            x = x + h @ self.w[p + "mlp.c_proj.weight"] + self.w[p + "mlp.c_proj.bias"]
        x = layer_norm(x, self.w["ln_f.weight"], self.w["ln_f.bias"])
        logits = x @ self.w["wte.weight"].T
        return (logits, attn_maps) if want_attention else logits
