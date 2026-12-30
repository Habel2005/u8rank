import csv
import html
import json
from pathlib import Path
import random
import sqlite3
import subprocess
import tempfile
import unicodedata as u
import urllib.parse

from reference.codec import PROFILES, encode, decode, verify, estimate_encoded_size

cli = 'bin/u8rank'
out = Path('benchmarks/results')
conn = sqlite3.connect(':memory:')
conn.execute("CREATE TABLE records(value TEXT NOT NULL)")
rng = random.Random(8291)
table = []
transforms = {kind: (lambda s, kind=kind: u.normalize(kind, s))
              for kind in ('NFC', 'NFD', 'NFKC', 'NFKD')}
transforms.update(trim=str.strip, lower=str.lower, upper=str.upper,
                  wrap=lambda s: '\n'.join(s[i:i+72] for i in range(0, len(s), 72)),
                  html=html.escape, xml=lambda s: html.escape(s, quote=False),
                  url=lambda s: urllib.parse.quote(s, safe=''),
                  html_roundtrip=lambda s: html.unescape(html.escape(s)),
                  url_roundtrip=lambda s: urllib.parse.unquote(urllib.parse.quote(s, safe='')))


def run(*args, data=None, success=True):
    r = subprocess.run([cli, *args], input=data, capture_output=True)
    assert (r.returncode == 0) == success, (args, r.stderr)
    if not success:
        assert not r.stdout
    return r.stdout


with tempfile.TemporaryDirectory() as tmp:
    file = Path(tmp)/'output.txt'
    for p, b in PROFILES.items():
        for n in (0, 1, b.k-1, b.k, b.k+1, 1024, 120013):
            d = rng.randbytes(n)
            s = encode(d, p)
            raw = s.encode()
            assert run("encode", "-", "--profile", p, data=d) == raw
            assert run("decode", data=raw) == d
            assert json.loads(run("inspect", data=raw))["Length"] == n
            assert run("verify", data=raw) == b'OK\n'
            run("verify", data=raw+b'\n', success=False)
            file.write_text(s, encoding='utf8')
            assert decode(file.read_text(encoding='utf8')) == d
            conn.execute("INSERT INTO records VALUES (?)", (s,))
            value, size = conn.execute("SELECT value,length(CAST(value AS BLOB)) "
                                       "FROM records ORDER BY rowid DESC LIMIT 1").fetchone()
            assert size == len(raw) and decode(value) == d
            for flag in (True, False):
                serialized = json.dumps({'data': s}, ensure_ascii=flag, separators=(',', ':')).encode()
                assert decode(json.loads(serialized)['data']) == d
        for label, fn in transforms.items():
            changed = fn(s)
            valid = verify(changed)
            table.append([p, label, n, len(raw), len(changed.encode()), changed == s,
                          valid and decode(changed) == d])
        print(p, 'SQLite + CLI + file + JSON: 7 sizes, tails', b.tail)
        print(p, 'last failing n through 10000:', max(n for n in range(10001)
              if 5*estimate_encoded_size(n, p) > 6*n))
    prior = file.read_bytes()
    run('encode', '-o', file, data=b'test', success=False)
    assert file.read_bytes() == prior
    binary = Path(tmp)/'out'
    run('decode', '-o', binary, data=prior[:-1], success=False)
    assert not binary.exists()
    run('decode', file, '-o', binary)
    assert binary.read_bytes() == d
    run('encode', '--limit', '1', data=b'xx', success=False)
    run('decode', '--limit', '1', data=prior, success=False)
    assert json.loads(run('compare', '--input', binary))['binary'] == len(d)
    assert json.loads(run('benchmark', '--dataset', binary))['input'] == len(d)
    assert json.loads(run('capacity', '--size', '42'))['frame'] == 71

with (out/'transport.csv').open('w') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow('profile transform n before after unchanged exact'.split())
    w.writerows(table)
print('UCD', u.unidata_version)
group = ''.join(PROFILES['C'].groups)
for form in ('NFKC', 'NFC'):
    changes = sum(u.normalize(form, a+b) != a+b for a in group for b in group)
    print(form, 'C pairs', len(group)**2, 'changes', changes)
