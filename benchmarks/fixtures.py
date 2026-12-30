"""All fixtures are synthetic and released under the project license."""
import hashlib
import io
import json
from pathlib import Path
import random
import zipfile

from PIL import Image

CORPUS = Path('benchmarks/corpus')


def sha(d):
    return hashlib.sha256(d).hexdigest()


def pdf(number):
    text = f'BT /F1 14 Tf 40 120 Td (U8Rank test page {number}) Tj ET\n'
    objects = ['<< /Type /Catalog /Pages 2 0 R >>',
               '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 320 200] '
               '/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
               '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
               f'<< /Length {len(text)} >>\nstream\n{text}endstream']
    s = '%PDF-1.4\n'
    xref = 'xref\n0 6\n0000000000 65535 f \n'
    for index, obj in enumerate(objects, 1):
        xref += f'{len(s):010d} 00000 n \n'
        s += f'{index} 0 obj\n{obj}\nendobj\n'
    return (s + xref + f'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{len(s)}\n%%EOF\n').encode()


def generate():
    sizes = [0, 1, 2, 3, 21, 22, 23, 26, 27, 28, 41, 42, 43, 83, 84, 85, 2199, 2309, 2310,
             1024, 10240, 102400, 600000, 614400, 1048576, 2097169]
    for seed in (8311, 9173, 48121):
        for n in (sizes if seed == 8311 else [102400, 600000, 614400]):
            yield f'r{seed}-{n}', random.Random(seed*10000000+n).randbytes(n)
    for n in (1024, 102400, 600000):
        yield f'zero-{n}', bytes(n)
        yield f'ff-{n}', b'\xff'*n
        yield f'ascending-{n}', bytes(range(256))*(n//256) + bytes(range(n % 256))
    for i, side in enumerate((64, 237)):
        rng = random.Random(710+i)
        rows = [dict(index=j, value=rng.randrange(50000), name=f'café {j} ☀') for j in range(side)]
        data = json.dumps(rows, ensure_ascii=False).encode()
        yield f'rows{i}.json', data
        yield f'words{i}.txt', ('Hej, 世界! Café.\nΚαλημέρα. नमस्ते.\n'*side).encode()
        yield f'code{i}.py', ''.join(f'def step_{j}(x):\n    return x + {j}\n' for j in range(side)).encode()
        yield f'doc{i}.xml', ('<set>'+''.join(f'<item id="{j}"/>' for j in range(side))+'</set>').encode()
        yield f'page{i}.pdf', pdf(side)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            meta = zipfile.ZipInfo('rows.json', date_time=(2001, 1, 1, 0, 0, 0))
            meta.create_system = 3
            z.writestr(meta, data, compress_type=zipfile.ZIP_DEFLATED)
        yield f'archive{i}.zip', buf.getvalue()
        # Structured gradient and noisy RGB raster. No private photographs.
        pixels = (bytes((x*3+y*2+c*61) % 256 for y in range(side) for x in range(side)
                        for c in range(3)) if i == 0 else rng.randbytes(3*side*side))
        im = Image.frombytes('RGB', (side, side), pixels)
        for fmt in ('JPEG', 'PNG', 'WEBP'):
            buf = io.BytesIO()
            im.save(buf, fmt, quality=84)
            Image.open(io.BytesIO(buf.getvalue())).load()
            yield f'image{i}.{fmt.lower()}', buf.getvalue()


def build():
    CORPUS.mkdir(exist_ok=True)
    manifest = []
    for name, data in generate():
        (CORPUS/name).write_bytes(data)
        manifest.append(dict(file=name, n=len(data), sha256=sha(data)))
    Path('benchmarks/results/corpus.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return manifest
