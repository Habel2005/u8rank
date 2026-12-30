"""Explore finite blocks on development data only. No UR1 framing in this sweep."""
import base64
import cProfile
import csv
import io
import json
from pathlib import Path
import pstats
import random
import statistics
import subprocess
import tempfile
import time

from reference.codec import ALPHABET, Book, book, encode, decode

results = Path('benchmarks/results')
data = random.Random(725).randbytes(16384)
with tempfile.TemporaryDirectory() as directory:
    file = Path(directory) / 'input'
    file.write_bytes(data)
    raw = subprocess.check_output(['node', 'benchmarks/node.mjs', file, directory])
    for name, info in json.loads(raw).items():
        print(name, (file.parent/name).stat().st_size, info['json'])
for fn, inv in [(base64.b64encode, base64.b64decode), (base64.b85encode, base64.b85decode)]:
    out = fn(data)
    assert inv(out) == data
    print(fn.__name__, len(out), len(json.dumps(out.decode())))
with cProfile.Profile() as profile:
    assert decode(encode(data)) == data
buf = io.StringIO()
pstats.Stats(profile, stream=buf).strip_dirs().sort_stats('tottime').print_stats(12)
(results/'profile.txt').write_text(buf.getvalue())

def measure(fn):
    value = fn()
    samples = []
    for _ in range(5):
        start = time.perf_counter_ns()
        assert value == fn()
        samples.append(time.perf_counter_ns() - start)
    return value, samples

with (results/'pilot.csv').open('w') as f:
    out = csv.writer(f, lineterminator='\n')
    out.writerow('profile M K bytes payload_pct setup_ns encode_MiBs decode_MiBs enc_ns dec_ns'.split())
    for p, name in [('A', None), ('C', 'curated'), ('W', 'wide'), ('strict', 'curated')]:
        for m in (6, 16, 27, 31, 32, 50, 64, 94, 128, 256, 512, 1024):
            start = time.perf_counter_ns()
            b = book(name, m)
            if p == 'strict':
                import unicodedata as u
                b = Book([b.groups[0], ''.join(x for x in b.groups[1] if u.normalize('NFD', x) == x)], m)
            setup = time.perf_counter_ns() - start
            parts = [data[j:j+b.k] for j in range(0, len(data), b.k)]
            widths = [m if len(part) == b.k else b.tail[len(part)] for part in parts]
            strings, enc = measure(lambda: [b.unrank(int.from_bytes(part, 'big'), w)
                                            for part, w in zip(parts, widths)])
            recovered, dec = measure(lambda: [b.rank(s, w).to_bytes(len(part), 'big')
                                               for part, s, w in zip(parts, strings, widths)])
            assert b''.join(recovered) == data and len(''.join(strings).encode()) == sum(widths)
            speed = [len(data)*1e9/1048576/statistics.median(s) for s in (enc, dec)]
            out.writerow([p, m, b.k, sum(widths), 100*(sum(widths)/len(data)-1), setup,
                          *speed, json.dumps(enc), json.dumps(dec)])
