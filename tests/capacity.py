"""Compare computed integers exactly and allow cross-platform libm rounding."""
import csv
from math import isclose

with open('benchmarks/results/capacity.csv') as recorded, open('.cache/capacity.csv') as now:
    for old, new in zip(csv.DictReader(recorded), csv.DictReader(now), strict=True):
        assert old.keys() == new.keys()
        for key in old:
            if key in ('lambda', 'bits_per_byte', 'ideal_pct', 'payload_pct', 'efficiency_pct'):
                assert isclose(float(old[key]), float(new[key]), rel_tol=1e-12), (key, old, new)
            else:
                assert old[key] == new[key], (key, old, new)
