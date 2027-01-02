#!/usr/bin/env python3
"""Numbers in docs that are neither a results value nor a ratio of two of them."""
import re, sys, pathlib, csv, json

MULT = re.compile(r'(?<![\d.])(\d[\d ,]*\d|\d)\s*(?:x|×)(?![a-zA-Z])')
NS   = re.compile(r'(?<![\d.])(\d+\.\d+)\s*ns\b')

def pool(root):
    v=set()
    for p in root.rglob('results/**/*.csv'):
        try:
            for row in csv.reader(p.open()):
                for c in row:
                    try: v.add(float(c))
                    except ValueError: pass
        except Exception: pass
    for p in root.rglob('results/**/*.json'):
        try:
            def w(o):
                if isinstance(o,dict):
                    for x in o.values(): w(x)
                elif isinstance(o,list):
                    for x in o: w(x)
                elif isinstance(o,(int,float)): v.add(float(o))
            w(json.load(p.open()))
        except Exception: pass
    return v

def derivable(c, P, tol=0.02):
    for a in P:
        if a==0: continue
        if abs(a/c - round(a/c,0)) < tol*max(1,round(a/c,0)) or True:
            r=a/c
            if any(abs(r-x)<=1e-6 for x in P): return True
            r=a*c
            if any(abs(r-x)<=1e-6 for x in P): return True
    return False

root=pathlib.Path(sys.argv[1]); P=pool(root)
hits=[]
for md in root.rglob('*.md'):
    if '.git' in str(md): continue
    try: t=md.read_text(errors='ignore')
    except Exception: continue
    for m in MULT.finditer(t):
        raw=m.group(1).replace(' ','').replace(',','')
        try: v=float(raw)
        except ValueError: continue
        if v<2 or v>10_000_000: continue
        if any(abs(v-x)<=0.6 for x in P): continue
        if derivable(v,P): continue
        hits.append((str(md.relative_to(root)),m.group(0).strip()))
    for m in NS.finditer(t):
        v=float(m.group(1))
        if any(abs(v-x)<=0.2 for x in P): continue
        hits.append((str(md.relative_to(root)),m.group(0)))
print(f"{root.name}: {len(P)} pool numbers")
seen=set()
for f,txt in hits:
    if (f,txt) in seen: continue
    seen.add((f,txt)); print(f"  {f:<50} {txt}")
