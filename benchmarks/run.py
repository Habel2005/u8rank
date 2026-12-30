"""Run from the project root with PYTHONPATH=. and both Go binaries built."""
import base64
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import tempfile
import time

import PIL
from PIL import features
from fixtures import CORPUS, build, sha
import reference as ref
from reference.codec import PROFILES

OUT = Path('benchmarks/results')
OUT.mkdir(exist_ok=True)
assert __debug__, 'assertions required'


def output(*cmd):
    return subprocess.check_output(cmd, text=True).strip()


def revision():
    files = [Path('go.mod'), Path('book.go'), Path('u8rank.go'), Path('alphabets/v1.json'),
             Path('benchmarks/package-lock.json'), Path('benchmarks/measure/main.go'),
             Path('benchmarks/vendor/base122/base122.js')]
    for glob in ['cmd/u8rank/*.go', 'reference/*.py', 'js/*.mjs', 'benchmarks/*.mjs',
                 'benchmarks/fixtures.py', 'benchmarks/run.py']:
        files.extend(Path('.').glob(glob))
    hashes = {str(f): sha(f.read_bytes()) for f in sorted(files)}
    return dict(source_sha256=sha(json.dumps(hashes, sort_keys=True).encode()), files=hashes)


def machine():
    cpu = platform.processor()
    ram = os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES')
    if sys.platform == 'darwin':
        try:
            cpu = output('sysctl', '-n', 'machdep.cpu.brand_string')
        except subprocess.CalledProcessError:
            cpu = os.environ.get('BENCH_CPU', 'unavailable')
    return dict(**revision(), os=platform.platform(), arch=platform.machine(), cpu=cpu,
                ram=ram, go=output('go', 'version'), flags='go build -trimpath', python=sys.version,
                node=output('node', '-v'), pillow=PIL.__version__, webp=features.version('webp'),
                jpeg=features.version('libjpeg_turbo'), zlib=features.version('zlib'),
                warmups=1, samples=5, date_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))


def pycase(data, name, enc, dec, directory):
    loops = max(1, (2048+max(1, len(data))-1)//max(1, len(data)))

    def measure(fn, arg):
        result = fn(arg)
        samples = []
        for _ in range(5):
            start = time.perf_counter_ns()
            for _ in range(loops):
                result = fn(arg)
            samples.append((time.perf_counter_ns()-start)/loops)
        return result, samples

    value, en = measure(enc, data)
    recovered, de = measure(dec, value)
    assert data == recovered
    (directory/name).write_bytes(value.encode() if isinstance(value, str) else value)
    return dict(enc=en, dec=de, loops=loops, hash=sha(recovered))


def stats(info, n):
    result = dict(loops=info['loops'])
    for op in ('enc', 'dec'):
        samples = info[op]
        m = median(samples)
        result.update({op+'_ns': m, op+'_mad_ns': median(abs(x-m) for x in samples),
                       op+'_MiBs': n*1e9/(1048576*m) if n and m else None,
                       op+'_samples_ns': json.dumps(samples)})
    return result


def evaluate(item, directory):
    file = CORPUS / item['file']
    data = file.read_bytes()
    n = len(data)
    info = json.loads(output('bin/measure', file, directory))
    info.update(json.loads(output('node', 'benchmarks/node.mjs', file, directory)))
    for name, enc, dec in [('hex', bytes.hex, bytes.fromhex),
                           ('base64url', base64.urlsafe_b64encode, base64.urlsafe_b64decode),
                           ('base85', base64.b85encode, base64.b85decode)]:
        info[name] = pycase(data, name, enc, dec, directory)
    if file.name in ('r8311-1024', 'r8311-600000', 'r8311-2097169'):
        info['py-C'] = pycase(data, 'py-C', ref.encode, ref.decode, directory)
        info.update(json.loads(output('node', 'benchmarks/node.mjs', file, directory, 'js-C')))
        assert (directory/'py-C').read_bytes() == (directory/'js-C').read_bytes() == (directory/'C').read_bytes()
    js = json.loads(output('node', 'benchmarks/json.mjs', file, directory))
    b64 = (directory/'base64').stat().st_size
    for name, measurement in [('raw', None), *info.items()]:
        raw = name == 'raw'
        wire = data if raw else (directory/name).read_bytes()
        length = len(wire)
        label = name[-1] if name[-1] in PROFILES else None
        header = 21 if label else 0
        payload = length-header
        direct = escaped = units = chars = go = None
        digest = item['sha256']
        timing = {k: None for k in stats(info['C'], n)}
        tail = tail_output = None
        if not raw:
            text = wire.decode()
            chars, units = len(text), len(text.encode('utf-16-le'))//2
            for flag in (True, False):
                value = json.dumps(text, ensure_ascii=flag).encode()
                parsed = json.loads(value)
                assert parsed == text
                if flag:
                    escaped = len(value)
                else:
                    direct = len(value)
                    if label:
                        assert value == b'"'+wire+b'"' and ref.decode(parsed) == data
            assert direct == js[name] == measurement.get('json', direct)
            assert units == measurement.get('units', units)
            if label:
                b = PROFILES[label]
                tail = n % b.k
                tail_output = b.tail[tail]
                assert ref.estimate_encoded_size(n, label) == length
            digest = measurement['hash']
            go = measurement.get('go_default')
            timing = stats(measurement, n)
        assert digest == item['sha256']
        yield dict(file=file.name, codec=name, n=n, codepoints=chars, utf16=units, payload=payload,
                   frame=length, framing=header, tail_in=tail, tail_out=tail_output,
                   tail_extra=tail_output-tail if label else None, json_utf8=direct,
                   json_ascii=escaped, json_js=js.get(name), json_go_default=go,
                   expansion=length/n if n else None, overhead_pct=100*(length/n-1) if n else None,
                   payload_pct=100*(payload/n-1) if n else None,
                   saved_base64_pct=100*(1-length/b64) if b64 else None,
                   json_saved_pct=100*(1-direct/(b64+2)) if direct else None,
                   roundtrip=True, decoded_sha256=digest, **timing)


if __name__ == '__main__':
    (OUT/'machine.json').write_text(json.dumps(machine(), indent=2)+'\n')
    rows = build()
    writer = None
    with (OUT/'sizes.csv').open('w') as f:
        for i, item in enumerate(rows, 1):
            print(i, len(rows), item['file'], flush=True)
            with tempfile.TemporaryDirectory() as tmp:
                for row in evaluate(item, Path(tmp)):
                    if writer is None:
                        writer = csv.DictWriter(f, fieldnames=row, lineterminator='\n')
                        writer.writeheader()
                    writer.writerow(row)
                f.flush()
