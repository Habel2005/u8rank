"""Prove frame breakpoints by residue class and test two unshipped profiles."""
import json
import random
import unicodedata as u
from pathlib import Path
from reference.codec import PROFILES, Book

out = {}
for p, b in PROFILES.items():
    info = dict(count=str(b.c[b.cost]), tails=b.tail[:-1])
    step = 6*b.k-5*b.cost
    if step > 0:
        for framing in (21, 23):
            # q is the largest full-block count with 5*size-6*n still positive.
            last = max(b.k*((5*(framing+b.tail[r])-6*r-1)//step)+r for r in range(b.k))
            info['first_guaranteed_'+str(framing)] = last+1
    out[p] = info

a, c = PROFILES['C'].groups
d = random.Random(3923).randbytes(65536)
for name, b in [('html', Book([''.join(x for x in a if x not in '<>&'), c], 67)),
                ('strict', Book([a, ''.join(x for x in c if u.normalize('NFD', x) == x)], 73))]:
    words = []
    for start in range(0, len(d), b.k):
        part = d[start:start+b.k]
        m = b.tail[len(part)]
        word = b.unrank(int.from_bytes(part, 'big'), m)
        assert b.rank(word, m).to_bytes(len(part), 'big') == part
        words.append(word)
    s = ''.join(words)
    out[name] = dict(k=b.k, m=b.cost, n=len(d), payload=len(s.encode()),
                     html_sensitive=sum(s.count(ch) for ch in '<>&'),
                     unchanged={k: u.normalize(k, s) == s for k in ['NFC', 'NFKC', 'NFD', 'NFKD']})
Path('benchmarks/results/constraints.json').write_text(json.dumps(out, indent=2)+'\n')
