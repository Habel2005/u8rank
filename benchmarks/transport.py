"""Run with PYTHONPATH=. after fixture generation. Only synthetic data."""
import base64
import csv
import gzip
import json
import platform
import statistics
import subprocess
import time
import zlib
from pathlib import Path

import reference
from fixtures import build, CORPUS, sha

OUT = Path('benchmarks/results')
NODE = """
const fs=require('node:fs'), z=require('node:zlib'), assert=require('node:assert')
const input=fs.readFileSync(0)
if(process.argv[1]==='91'){
 const b=require('./benchmarks/node_modules/node-base91')
 const text=b.encode(input)
 assert(input.equals(b.decode(text)))
 process.stdout.write(text)
}else{
 const run=()=>z.brotliCompressSync(input,{params:{[z.constants.BROTLI_PARAM_QUALITY]:5,
   [z.constants.BROTLI_PARAM_LGWIN]:22,[z.constants.BROTLI_PARAM_MODE]:0}})
 let result=run(), samples=[]
 for(let i=0;i<5;i++){
  const start=process.hrtime.bigint()
  result=run()
  samples.push(Number(process.hrtime.bigint()-start)/1e6)
 }
 assert(input.equals(z.brotliDecompressSync(result)))
 console.log(JSON.stringify([result.length,samples,process.versions.brotli,process.version]))
}
"""

def node(mode, data):
    return subprocess.check_output(['node', '-e', NODE, mode], input=data)

def compress(data):
    samples = []
    for _ in range(6):
        start = time.perf_counter_ns()
        packed = gzip.compress(data, compresslevel=6, mtime=0)
        samples.append((time.perf_counter_ns()-start)/1e6)
    assert gzip.decompress(packed) == data
    return len(packed), samples[1:]

def main():
    items = build()
    with (OUT/'compression.csv').open('w') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow('file codec input text json gzip brotli gzip_ms brotli_ms gzip_trials_ms brotli_trials_ms sha256'.split())
        for item in items:
            name = item['file']
            if not (name.startswith('image') or name.endswith('-600000') and name.startswith('r')):
                continue
            data = (CORPUS/name).read_bytes()
            assert sha(data) == item['sha256']
            for codec, text in [('Base64', base64.b64encode(data).decode()),
                                ('Base85', base64.b85encode(data).decode()),
                                ('basE91', node('91', data).decode()),
                                ('UR1 C', reference.encode(data))]:
                wire = json.dumps(text, ensure_ascii=False).encode()
                assert json.loads(wire) == text
                if codec != 'basE91':
                    decoder = {'UR1 C': reference.decode, 'Base64': base64.b64decode,
                               'Base85': base64.b85decode}[codec]
                    assert decoder(text) == data
                gz, gt = compress(wire)
                br, bt, version, runtime = json.loads(node('br', wire))
                w.writerow([name, codec, len(data), len(text.encode()), len(wire), gz, br,
                            statistics.median(gt), statistics.median(bt), gt, bt, sha(data)])
    (OUT/'compression.json').write_text(json.dumps(dict(python=platform.python_version(),
        zlib=zlib.ZLIB_RUNTIME_VERSION, node=runtime, brotli=version, gzip_level=6, mtime=0,
        quality=5, lgwin=22, mode=0, warmups=1, samples=5), indent=2)+'\n')

if __name__ == '__main__':
    main()
