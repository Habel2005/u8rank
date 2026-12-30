"""Identical malformed bytes through the public entry points of all three languages."""
import json
from pathlib import Path
import subprocess
from reference import encode, verify
from reference.codec import PROFILES

bad = [b'', b'UR1', b'UR1Cffffffff:00000000', b'UR1C100000000:00000000']
for p, b in PROFILES.items():
    s = encode(bytes(b.k+1), p).encode()
    bad.extend([s[:-1], s+b'x', b'\xef\xbb\xbf'+s, s+b'\n', b'UR0'+s[3:],
                b'UR1?'+s[4:], s[:4]+b'+0000001'+s[12:], s[:4]+b'000000AA'+s[12:],
                s[:12]+b'_'+s[13:], s[:-8]+b'ABCDEFGH', s[:-8]+b'00000000',
                s[:12]+b'0'+s[12:], s[:13]+s[13+b.cost:], s[:13]+s[13:13+b.cost]+s[13:],
                s[:12+b.cost]+'¢'.encode()+s[14+b.cost:]])
    for x in [b'\0', b'\x7f', b' ', b'"', b'\\', b'\x80', b'\xc0\x80', b'\xf0\x80\x80\x80',
              b'\xed\xa0\x80', b'\xcf', b'\xf4\x90\x80\x80', '☀'.encode(), '🚫'.encode()]:
        bad.append(s[:13]+x+s[13+len(x):])
    for n in range(1, b.k+1):
        valid = encode(bytes(n), p).encode()
        over = b.unrank(256**n, b.tail[n]).encode()
        bad.append(valid[:13]+over+valid[-8:])
for i, frame in enumerate(bad):
    assert not verify(frame), i
    result = subprocess.run(['bin/u8rank', 'decode'], input=frame, capture_output=True)
    assert result.returncode == 1 and result.stdout == b'' and b'panic' not in result.stderr, i
code = """
import fs from 'node:fs'
import {verify} from './js/index.mjs'
for (const h of JSON.parse(fs.readFileSync(0))) {
  if (verify(Buffer.from(h, 'hex'))) throw new Error(h)
}
"""
subprocess.run(['node', '--input-type=module', '-e', code],
               input=json.dumps([b.hex() for b in bad]).encode(), check=True)
print(len(bad), 'malformed or unused-rank frames rejected by Python, Go and JS')
