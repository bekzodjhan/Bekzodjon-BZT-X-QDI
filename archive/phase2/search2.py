import json, re, time, urllib.parse, urllib.request, pathlib
Q = {
 "X1": 'all:"exponent bits" AND all:"mantissa bits"',
 "X2": 'all:"bit allocation" AND all:"exponent" AND all:"mantissa"',
 "X3": 'abs:"floating-point format" AND abs:"trade-off"',
 "X4": 'abs:"number of representable" AND abs:"values"',
 "X5": 'abs:"dynamic range" AND abs:"precision" AND abs:"tradeoff" AND abs:"format"',
 "X6": 'abs:"tailored precision" OR abs:"application-specific number format"',
 "X7": 'abs:"mixed-precision" AND abs:"format" AND abs:"optimal"',
 "X8": 'abs:"exact accumulation" OR abs:"faithfully rounded"',
 "X9": 'abs:"dot product" AND abs:"reproducib"',
 "X10": 'ti:"number format" OR ti:"number representation"',
}
def fetch(q, n=10):
    url = ("https://export.arxiv.org/api/query?search_query=" + urllib.parse.quote(q)
           + f"&start=0&max_results={n}&sortBy=relevance")
    raw = urllib.request.urlopen(url, timeout=60).read().decode()
    out=[]
    for m in re.finditer(r"<entry>(.*?)</entry>", raw, re.S):
        e=m.group(1)
        def g(t):
            mm=re.search(rf"<{t}>(.*?)</{t}>", e, re.S)
            return re.sub(r"\s+"," ",mm.group(1)).strip() if mm else ""
        out.append({"id":g("id").split("/abs/")[-1],"title":g("title"),"published":g("published")[:10]})
    return out
hits=json.load(open("arxiv_hits.json"))
for k,q in Q.items():
    try: hits[k]={"query":q,"results":fetch(q)}
    except Exception as exc: hits[k]={"query":q,"error":str(exc)}
    time.sleep(3.1)
    print(f"\n## {k} :: {q}")
    for r in hits[k].get("results",[]):
        print(f"  {r['published']} {r['id']:14s} {r['title'][:88]}")
pathlib.Path("arxiv_hits.json").write_text(json.dumps(hits, indent=1))
