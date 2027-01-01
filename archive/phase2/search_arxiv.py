#!/usr/bin/env python3
"""Phase 2 prior-art search. Saves every hit to arxiv_hits.json (title, id, date, authors).
Query strings are pre-registered in RESEARCH_PLAN.md D.2; this file adds the H-specific ones."""
import json, re, time, urllib.parse, urllib.request, pathlib

QUERIES = {
 "H1a": 'abs:"floating-point" AND abs:"optimal" AND abs:"number of bits"',
 "H1b": 'abs:"floating point" AND abs:"information theory"',
 "H1c": 'abs:"number format" AND abs:"precision"',
 "H1d": 'abs:"quantizer" AND abs:"high-resolution" AND abs:"density"',
 "H1e": 'abs:"companding"',
 "H1f": 'abs:"code density" AND abs:"quantization"',
 "H1g": 'ti:"floating-point" AND ti:"optimal"',
 "H2a": 'abs:"nonuniform quantizer" AND abs:"optimal"',
 "H2b": 'abs:"dyadic" AND abs:"codebook"',
 "H2c": 'abs:"logarithmic quantization"',
 "H3a": 'abs:"relative error" AND abs:"absolute error" AND abs:"tradeoff" AND abs:"floating"',
 "H3b": 'abs:"tapered" AND abs:"precision" AND abs:"format"',
 "H3c": 'abs:"bfloat16" OR abs:"fp8" AND abs:"error bound"',
 "H4a": 'abs:"Kulisch" OR abs:"long accumulator"',
 "H4b": 'abs:"exact dot product"',
 "H5a": 'abs:"order-preserving" AND abs:"floating-point" AND abs:"encoding"',
}

def fetch(q, n=8):
    url = ("https://export.arxiv.org/api/query?search_query=" + urllib.parse.quote(q)
           + f"&start=0&max_results={n}&sortBy=relevance")
    raw = urllib.request.urlopen(url, timeout=60).read().decode()
    out = []
    for m in re.finditer(r"<entry>(.*?)</entry>", raw, re.S):
        e = m.group(1)
        def g(tag):
            mm = re.search(rf"<{tag}>(.*?)</{tag}>", e, re.S)
            return re.sub(r"\s+", " ", mm.group(1)).strip() if mm else ""
        out.append({
            "id": g("id").split("/abs/")[-1],
            "title": g("title"),
            "published": g("published")[:10],
            "authors": [a for a in re.findall(r"<name>(.*?)</name>", e)][:4],
        })
    return out

hits = {}
for key, q in QUERIES.items():
    try:
        hits[key] = {"query": q, "results": fetch(q)}
    except Exception as exc:                       # noqa: BLE001
        hits[key] = {"query": q, "error": str(exc)}
    time.sleep(3.1)                                # arXiv asks for >=3s between calls
    print(f"{key}: {len(hits[key].get('results', []))} hits", flush=True)

pathlib.Path("arxiv_hits.json").write_text(json.dumps(hits, indent=1))
print("saved arxiv_hits.json")
