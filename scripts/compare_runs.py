"""Compare the deterministic observations of two completed runs on the same stack."""
import csv
import json
from pathlib import Path
import sys

first, second = map(Path, sys.argv[1:])
if not __debug__:
    raise RuntimeError('Assertions must be enabled')

def read(root, name):
    return json.loads((root/name).read_bytes())

sha = read(first, 'machine.json')['source_sha256']
assert sha == read(second, 'machine.json')['source_sha256']
print('Matching benchmark source SHA-256', sha)
for name in ['capacity.csv', 'constraints.json', 'corpus.json', 'pilot-baselines.txt', 'transport.csv']:
    assert (first/name).read_bytes() == (second/name).read_bytes(), name
    print('Byte-for-byte match', name)
count = len(read(first, 'corpus.json'))
with (first/'sizes.csv').open() as a, (second/'sizes.csv').open() as b:
    rows = 0
    for left, right in zip(csv.DictReader(a), csv.DictReader(b), strict=True):
        assert left.keys() == right.keys()
        for key in left:
            if not key.startswith(('enc_', 'dec_')):
                assert left[key] == right[key], (left['file'], left['codec'], key)
        rows += 1
    assert rows == 13*count + 6
print(count, 'fixture hashes matched')
print(rows, 'rows matched in every non-timing field including decoded SHA-256')
print('Timings and process high-water marks are intentionally excluded.')
