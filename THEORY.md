# How many bytes can a string hold?

A byte has 256 possible values, or eight bits. An encoder that recovers every input must be injective. If two inputs produce the same string, no decoder can choose between them. The counting argument concerns all possible contents, including files whose internal structure offers no useful compression.

## Equal costs

B bytes have 256^B possibilities. With A symbols and M positions there are A^M strings. Taking base-two logarithms of A^M ≥ 256^B gives M log₂(A) ≥ 8B. When every symbol costs one byte, the asymptotic expansion factor is at least 8/log₂(A). Subtract one for overhead. Even allowing shorter outputs adds only a constant factor to the number of strings by the geometric series formula.

| One-byte choices | Ideal overhead |
|---:|---:|
| 64 | 33.3333% |
| 85 | 24.8169% |
| 91 | 22.9295% |
| 92 | 22.6324% |
| 93 | 22.3399% |
| 94 | 22.0519% |
| 95 | 21.7683% |

The 95 printable choices include space. Excluding quote and backslash leaves 93, and excluding space leaves 92. Even 95 cannot guarantee 20%. Four-to-five Base85 has a practical full-block cost of 25%. Variable bit grouping makes the measured basE91 result content dependent.

## Unequal costs

The number of characters can mislead. The UTF-8 byte lengths of `a`, `¢` and `☀` are 1, 2 and 3. Each occupies one UTF-16 unit. A supplementary scalar like `🚀` takes two such units and four UTF-8 bytes. A string containing them all costs ten UTF-8 bytes.

For a freely concatenable alphabet let Aᵢ count symbols costing i bytes. D(m) counts strings costing exactly m bytes. Every nonempty string has a unique first scalar and suffix, giving disjoint alternatives.

```text
D(0) = 1, D(m < 0) = 0
D(m) = Σ Aᵢ D(m−i)                         for m > 0
G(z) = Σ D(m) z^m = 1 / (1 − Σ Aᵢ z^i)
```

Assume A₁>0 and at least two symbols. The sum Σ Aᵢ/λ^i is continuous and strictly decreasing on the positive axis, starts above one at λ=1 and tends to zero. Its unique value of λ with sum one determines the growth rate.

Here is a direct proof without a root separation assumption. Let h be the maximum width. The first h terms D(m)/λ^m, starting at zero, are positive since a one-byte symbol can always be repeated. From m=h onward every normalized term is a weighted average of previous terms with weights Aᵢ/λ^i summing to one. The initial positive minimum and finite maximum bound the whole sequence. Thus D(m) is Θ(λ^m). The sum through m has the same order by a geometric upper bound and its last term as a lower bound.

Any injective code with worst output length m for B-byte inputs must therefore satisfy 8B ≤ m log₂(λ)+O(1). Capacity is log₂(λ) bits per output byte. Exact enumerative blocks approach it as m grows because rounding down to whole input bytes costs less than eight bits per block. Transition constraints would require counts indexed by both remaining cost and state. None are imposed here. This argument follows the unequal-duration channel model in [Shannon, section 1](https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf).

### Checking the proposal

For two widths λ²=aλ+b, so λ=(a+√(a²+4b))/2. The table uses the independently generated [capacity sweep](benchmarks/results/capacity.csv).

| Profile | Counts by byte width | λ | Bits/byte | Ideal overhead |
|---|---|---:|---:|---:|
| ASCII control | 92 | 92 | 6.523562 | 22.6324% |
| Curated | 92, 1474 | 105.916609 | 6.726785 | 18.9275% |
| Wide | 92, 1888 | 109.277168 | 6.771848 | 18.1361% |
| Full, theoretical | 94, 1920, 61440, 1048576 | 115.830131 | 6.855867 | 16.6884% |

Direct JSON excludes 32 controls, quote and backslash from 128 single-byte code points, leaving 94 including space and DEL. Two-byte scalars span 0x80 through 0x7ff. The three-byte range loses 2,048 surrogates. Supplementary planes supply 0x100000 four-byte scalars. The [enumeration](reference/math_model.py) checks every scalar individually. These counts agree with [qntm’s JSON string analysis](https://qntm.org/jsonstring), restricted here to literal, unescaped scalars. A 10% worst-case target needs 7.2727 bits per byte, above even the full direct alphabet. Raw bytes and compression of a particular distribution change the question.

At expansion e with a=92 we need b ≥ λ₀²−92λ₀ where λ₀=2^(8/e). At e=1.20 the right hand side is 974.65584675. The script also checks the two nearest integers without a floating comparison, using λ³=(92²+b)λ+92b and the threshold 2^20. At 974 the ideal overhead is 20.0015%, at 975 it is 19.9992%. Both yield 213 bytes in a cost of 256, already 20.188% before framing. Portability has a real cost.

## From a count to an encoder

Order by first width, then first scalar's index, then suffix rank. With `a,b` at cost one and `¢` at cost two the counts begin 1, 2, 5, 12. At cost three, ranks 0 through 11 are

```text
aaa  aab  aba  abb  a¢  baa  bab  bba  bbb  b¢  ¢a  ¢b
```

For rank 9, the first two five-element intervals begin with a and b. Choose b and rank 4 in the suffix. Its first four strings are one-byte pairs, so choose ¢. In reverse, b contributes 5 and ¢ contributes 4.

Induction proves the construction. At cost zero the empty suffix has rank zero. At m>0 each width-w symbol owns a contiguous interval of length D(m−w). The recurrence says these intervals exactly partition [0,D(m)). Division selects a unique interval and remainder. By induction that remainder selects one suffix. Ranking adds the same interval offsets, reversing every step. This is a direct application of [enumerative coding](https://isl.stanford.edu/~cover/papers/transIT/0073cove.pdf).

K=⌊(bit_length(D(M))−1)/8⌋ is exact, including at powers of two. Use the first 256^K ranks. The decoder rejects the rest. Fixed-width big-endian recovery preserves every leading zero. Unique framing fixes the block boundaries and the last k, so both decode(encode(x))=x and encode(decode(s), profile(s))=s hold for canonical frames. The CRC is deterministic and unnecessary to the counting proof.

| M | 16 | 32 | 50 | 64 | 128 | 256 | 512 | 1024 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C input K | 13 | 26 | 42 | 53 | 107 | 215 | 430 | 861 |
| W input K | 13 | 27 | 42 | 54 | 108 | 216 | 433 | 866 |

All the proposed representative capacities checked out. D(32) for W has 217 bits, enough for 27 bytes. C uses 337 bits at cost 50, yielding 42 input bytes and 99.8991% of its asymptotic rate. At 256 the ratio is slightly worse. Whole-byte rounding makes the frontier uneven.

## Exact finite-size guarantee

Write N=qK+r, 0≤r<K. T(r) is the smallest m with D(m)≥256^r. For fixed cost F outside the payload, the size S=F+Mq+T(r) depends only on N. A 20% limit is equivalent to

```text
5S − 6N = 5F + 5T(r) − 6r − (6K−5M)q ≤ 0.
```

For C and W the coefficient 6K−5M is 2. For each residue the last failing q is floor((5F+5T(r)−6r−1)/2). Taking the largest corresponding N over all residues gives an exact cutoff for every larger input. [The script](benchmarks/constraints.py) uses integer arithmetic and retains [each tail cost](benchmarks/results/constraints.json).

| Profile | Fixed payload overhead | First N guaranteed for frame, F=21 | First N guaranteed with quotes, F=23 |
|---|---:|---:|---:|
| C | 19.047619% | 2,290 | 2,500 |
| W | 18.518519% | 1,470 | 1,605 |
| A | 22.727273% | never | never |

For C, 2,289 encodes to 2,747 and fails. The next length encodes to 2,748 and meets the target exactly. Some earlier lengths pass too. The JSON bound assumes literal UTF-8 with only surrounding quotes. It excludes property names, optional escapes, whitespace and outer objects.

## Exact fast path

The Go block loop uses six little-endian 64-bit limbs internally. Rank intervals never exceed the 337-bit maximum count. The quotient is smaller than the group size. For suffix count d let s=max(0,bit_length(d)−48). Compute q̂=floor(floor(R/2^s)/floor(d/2^s)). If s=0 this is exact. Otherwise set D=floor(d/2^s)≥2^47. For the true q, qd≤R<(q+1)d. Thus qD≤floor(R/2^s) and R/2^s<(q+1)(D+1). Since q+1≤1888<D, q̂ is q or q+1. The shifted numerator fits in 59 bits. A borrow when subtracting q̂d requires exactly one add-back and decrement. This correction also works across limb boundaries. Decode uses multiply-adds of already bounded interval offsets. [Boundary tests](u8rank_test.go) try multiples and both neighbors, and [differential tests](paths_test.go) use Go big integers independently.
