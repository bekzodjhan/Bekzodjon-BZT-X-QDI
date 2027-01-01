import json, re, time, urllib.parse, urllib.request, pathlib
Q = {
 "H4a": 'abs:"exact accumulation" AND abs:"reduced precision"',
 "H4b": 'abs:"fixed-point" AND abs:"dynamic range" AND abs:"uniform"',
 "H4c": 'abs:"block floating point" AND abs:"error"',
 "H4d": 'abs:"shared exponent" AND abs:"precision"',
 "H4e": 'abs:"exact" AND abs:"summation" AND abs:"order"',
 "H4f": 'abs:"accumulator" AND abs:"width" AND abs:"floating-point"',
 "H4g": 'abs:"Kulisch"',
 "H4h": 'abs:"integer arithmetic" AND abs:"floating point" AND abs:"emulat"',
}
def fetch(q, n=8):
    url=("https://export.arxiv.org/api/query?search_query="+urllib.parse.quote(q)+f"&start=0&max_results={n}&sortBy=relevance")
    raw=urllib.request.urlopen(url, timeout=60).read().decode()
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
    for r in hits[k].get("results",[]): print(f"  {r['published']} {r['id']:14s} {r['title'][:86]}")
pathlib.Path("arxiv_hits.json").write_text(json.dumps(hits, indent=1))
