"""Exact codebook sizes. Only asymptotic reports use floating point."""
import math
from bisect import bisect_left


def counts(widths, maximum):
    c = [1]
    for m in range(1, maximum + 1):
        c.append(sum(a * c[m-i] for i, a in enumerate(widths, 1) if i <= m))
    return c


def capacity(n):
    k = (n.bit_length() - 1) // 8
    assert 256**k <= n < 256**(k + 1)
    return k


def tails(c, k):
    return [bisect_left(c, 256**n) for n in range(k + 1)]


def root(widths):
    lo, hi = 1, sum(widths) + 1
    for _ in range(80):
        x = (lo + hi) / 2
        if sum(a / x**i for i, a in enumerate(widths, 1)) > 1:
            lo = x
        else:
            hi = x
    return hi


if __name__ == "__main__":
    import csv
    import sys
    import unicodedata as u

    def admissible(i):
        return i >= 32 and i not in (34, 92) and not 0xd800 <= i <= 0xdfff

    bins = [0] * 4
    for i in range(0x110000):
        if admissible(i):
            bins[len(chr(i).encode()) - 1] += 1
    assert bins == [94, 1920, 61440, 1048576]
    x = 2**(8 / 1.2)
    threshold = math.ceil(x*x - 92*x)
    assert threshold == 975
    # Compare 2^20 to lambda^3 with exact integer squares at the threshold.
    for b in (974, 975):
        # lambda^3 = (92^2+b)lambda + 92b
        z = 92**2 + b
        assert ((92**2 + 4*b)*z*z >= (2*(2**20-92*b)-92*z)**2) == (b == 975)
    stable = sum(u.category(chr(i))[0] in 'LNPS' and u.normalize('NFKC', chr(i)) ==
                 chr(i) == u.normalize('NFD', chr(i)) for i in range(160, 2048))
    cases = {str(a): [a] for a in (64, 85, 91, 92, 93, 94, 95)}
    cases.update({f'n{b}': [92, b] for b in (900, 974, 975, 1000, 1100, 1200, 1300, 1400, 1600, 1800)})
    cases.update(A=[92], W=[92, 1888], C=[92, 1474], strict=[92, stable],
                 html=[89, 1474], full=bins)
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow('case a1 a2 a3 a4 lambda bits_per_byte ideal_pct M K payload_pct efficiency_pct'.split())
    for label, widths in cases.items():
        c = counts(widths, 1024)
        rate = math.log2(root(widths))
        for m in (6, 16, 27, 31, 32, 50, 64, 94, 128, 256, 512, 1024):
            k = capacity(c[m])
            out.writerow([label, *widths, *([0]*(4-len(widths))), root(widths), rate,
                          800/rate-100, m, k, 100*(m/k-1), 800*k/m/rate])
    assert capacity(counts([92, 1888], 32)[32]) == 27
    assert [capacity(counts([92, 1474], m)[m]) for m in (128, 256, 512, 1024)] == [107, 215, 430, 861]
