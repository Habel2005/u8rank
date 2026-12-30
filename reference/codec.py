"""A transparent implementation of the UR1 recurrence and wire grammar."""
import json
import re
import zlib
from pathlib import Path
from .math_model import counts, capacity, tails

MAX = 0xffffffff
DEFAULT = 16 << 20
ALPHABET = json.loads((Path(__file__).resolve().parents[1] / "alphabets/v1.json").read_bytes())


class CodecError(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class Book:
    def __init__(self, groups, cost):
        self.groups = groups
        self.cost = cost
        self.index = {s: (width, j) for width, group in enumerate(groups, 1)
                      for j, s in enumerate(group)}
        self.c = counts(list(map(len, groups)), cost)
        self.k = capacity(self.c[-1])
        self.tail = tails(self.c, self.k)

    def unrank(self, r, m):
        if not 0 <= r < self.c[m]:
            raise CodecError("rank")
        out = []
        while m:
            for w, group in enumerate(self.groups, 1):
                if w > m:
                    break
                unit = self.c[m-w]
                span = len(group) * unit
                if r < span:
                    i, r = divmod(r, unit)
                    out.append(group[i])
                    m -= w
                    break
                r -= span
            else:
                raise AssertionError("unreachable")
        assert r == 0
        return ''.join(out)

    def rank(self, s, m):
        r = 0
        for ch in s:
            if ch not in self.index:
                raise CodecError("alphabet")
            w, i = self.index[ch]
            if w > m:
                raise CodecError("boundary")
            for v in range(1, w):
                r += len(self.groups[v-1]) * self.c[m-v]
            m -= w
            r += i * self.c[m]
        if m:
            raise CodecError("boundary")
        return r


def book(name, m):
    return Book([''.join(map(chr, ALPHABET[g])) if g else '' for g in ('ascii', name)], m)


PROFILES = {'C': book('curated', 50), 'W': book('wide', 32), 'A': book(None, 27)}


def profile_for(label):
    if not isinstance(label, str) or label not in PROFILES:
        raise CodecError("profile")
    return PROFILES[label]


def limit(n, maximum):
    if type(n) is not int or type(maximum) is not int or not 0 <= n <= maximum <= MAX:
        raise CodecError("limit")


def estimate_encoded_size(n, profile='C'):
    limit(n, MAX)
    b = profile_for(profile)
    q, r = divmod(n, b.k)
    return 21 + q*b.cost + b.tail[r]


def encode(data, profile='C'):
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("expected bytes")
    limit(len(data), MAX)
    b = profile_for(profile)
    chunks = [f'UR1{profile}{len(data):08x}:']
    for start in range(0, len(data), b.k):
        part = data[start:start+b.k]
        m = b.cost if len(part) == b.k else b.tail[len(part)]
        chunks.append(b.unrank(int.from_bytes(part, 'big'), m))
    chunks.append(f'{zlib.crc32(data):08x}')
    return ''.join(chunks)


def _parse(value, maximum):
    limit(0, maximum)
    if not isinstance(value, (str, bytes)):
        raise TypeError("expected str or bytes")
    if len(value) < 21:
        raise CodecError("size")
    try:
        head = value[:13]
        if isinstance(head, bytes):
            head = head.decode('ascii')
        if not re.fullmatch(r'UR1[CAW][0-9a-f]{8}:', head):
            raise CodecError("header")
        n = int(head[4:12], 16)
        limit(n, maximum)
        size = estimate_encoded_size(n, head[3])
        if len(value) > size:
            raise CodecError("size")
        wire = value.encode() if isinstance(value, str) else value
        if len(wire) != size:
            raise CodecError("size")
        if not re.fullmatch(rb'[0-9a-f]{8}', wire[-8:]):
            raise CodecError("checksum")
        return wire, dict(profile=head[3], length=n, size=size, crc=wire[-8:].decode())
    except UnicodeError as e:
        raise CodecError("utf8") from e


def inspect_header(value, maximum=DEFAULT):
    return _parse(value, maximum)[1]


def decode(value, maximum=DEFAULT):
    wire, h = _parse(value, maximum)
    b = PROFILES[h['profile']]
    output = bytearray()
    i = 13
    while len(output) < h['length']:
        k = min(b.k, h['length'] - len(output))
        m = b.cost if k == b.k else b.tail[k]
        try:
            block = wire[i:i+m].decode('utf-8')
        except UnicodeError as e:
            raise CodecError('utf8') from e
        r = b.rank(block, m)
        if r >= 256**k:
            raise CodecError('rank')
        output.extend(r.to_bytes(k, 'big'))
        i += m
    if zlib.crc32(output) != int(h['crc'], 16):
        raise CodecError("checksum")
    return bytes(output)


def verify(value, maximum=DEFAULT):
    try:
        decode(value, maximum)
        return True
    except CodecError:
        return False
