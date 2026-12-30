"""Fresh child per trial. wait4 returns process high water RSS including startup."""
import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile

def run(cmd, dest):
    with dest.open('wb') as file:
        p = subprocess.Popen(cmd, stdout=file)
        _, status, ru = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
        assert p.returncode == 0
        return ru.ru_maxrss * (1 if sys.platform == 'darwin' else 1024)

with tempfile.TemporaryDirectory() as temp, open('benchmarks/results/memory.csv', 'w') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['codec', 'operation', 'n', 'peak_rss_bytes', 'trial'])
    d = Path(temp)
    for n in (102400, 2097169):
        src = Path('benchmarks/corpus') / f'r8311-{n}'
        wire, result = d/'frame', d/'raw'
        for p in ('C', 'W', 'A'):
            for tool in ('u8rank', 'stream'):
                for trial in range(3):
                    for op, source, dest in [('encode', src, wire), ('decode', wire, result)]:
                        opt = [p] if tool == 'stream' else ['--profile', p]
                        rss = run(['bin/'+tool, op, source, *opt], dest)
                        w.writerow([tool+'-'+p, op, n, rss, trial])
                    assert src.read_bytes() == result.read_bytes()
        for name in ('base64', 'base91', 'base122', 'base2048', 'base32768', 'base65536', 'js-C'):
            cmd = ['bin/measure'] if name == 'base64' else ['node', 'benchmarks/node.mjs']
            rss = run([*cmd, src, d, name], d/'metadata')
            w.writerow([name, 'whole benchmark worker', n, rss, 0])
        for name, funcs in [('base85', 'base64.b85decode(base64.b85encode(d))'),
                            ('hex', 'bytes.fromhex(d.hex())'),
                            ('base64url', 'base64.urlsafe_b64decode(base64.urlsafe_b64encode(d))'),
                            ('py-C', 'reference.decode(reference.encode(d))')]:
            code = ('import sys,base64,reference;d=open(sys.argv[1],"rb").read();'
                    'assert d==' + funcs)
            rss = run([sys.executable, '-c', code, src], d/'ok')
            w.writerow([name, 'roundtrip process', n, rss, 0])
