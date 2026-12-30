import json
import random
import sys
import unittest
from pathlib import Path
from reference.codec import (Book, PROFILES, CodecError, encode, decode, verify,
                             estimate_encoded_size, inspect_header)

VECTORS = Path("tests/vectors/v1.json")


def cases():
    for p, b in PROFILES.items():
        for n in (0, 1, 2, 3, b.k-1, b.k, b.k+1, 2*b.k, 3*b.k+7):
            data = random.Random(104729+n).randbytes(n)
            yield data, p
        for data in (b'\0', b'\xff', bytes(2*b.k), b'\xff'*b.k, b'\0Hello\0',
                     'Καλημέρα ☕'.encode(), bytes(range(256)), b'\xff\xc0\x80\xef'):
            yield data, p


class Reference(unittest.TestCase):
    def check(self, data, p):
        s = encode(data, p)
        self.assertEqual(len(s.encode()), estimate_encoded_size(len(data), p))
        self.assertEqual(decode(s), data)
        self.assertEqual(encode(decode(s.encode()), p), s)
        return s

    def test_toy(self):
        b = Book(['ab', '¢'], 6)
        for m in range(7):
            words = [b.unrank(r, m) for r in range(b.c[m])]
            self.assertEqual([b.rank(s, m) for s in words], list(range(b.c[m])))
            if m == 3:
                self.assertEqual(words, ['aaa', 'aab', 'aba', 'abb', 'a¢',
                                         'baa', 'bab', 'bba', 'bbb', 'b¢', '¢a', '¢b'])

    def test_all_short(self):
        for p in PROFILES:
            for k in (1, 2):
                for i in range(256**k):
                    self.check(i.to_bytes(k, 'big'), p)

    def test_all_tails(self):
        for p, b in PROFILES.items():
            self.assertEqual(b.tail[-1], b.cost)
            for n in range(3*b.k+2):
                for data in (bytes(n), b'\xff'*n, random.Random(17+n).randbytes(n)):
                    self.check(data, p)

    def test_vectors(self):
        for case in json.loads(VECTORS.read_bytes()):
            data = bytes.fromhex(case['hex'])
            self.assertEqual(self.check(data, case['profile']), case['text'])

    def test_bad(self):
        for p, b in PROFILES.items():
            good = encode(b'\xff', p)
            self.assertEqual(inspect_header(good)['length'], 1)
            for bad in [good[:-1], good+'!', good[:13]+'~~'+good[-8:], good[:-1]+'Z',
                        good[:13]+'\ud800!'+good[-8:], good.encode()[:13]+b'\xc0\x80'+good.encode()[-8:],
                        good.replace('UR1', 'UR2'), 'UR1Cffffffff:'+8*'0']:
                self.assertFalse(verify(bad))
            with self.assertRaises(CodecError):
                decode(good, 0)
            self.assertRaises(CodecError, decode, good[:13]+b.unrank(256, 2)+good[-8:])


if __name__ == '__main__':
    if '--write' in sys.argv:
        rows = [dict(profile=p, hex=d.hex(), text=encode(d, p)) for d, p in cases()]
        VECTORS.write_text(json.dumps(rows, indent=2)+'\n')
    else:
        unittest.main()
