# U8Rank wire specification · UR1

Version 1 is an experimental interchange format. The capitalized requirements below are normative. A frame carries exactly one finite byte string. No transport metadata belongs to it.

## Grammar and limits

```text
frame   = "UR1" profile length ":" payload crc
profile = "C" / "W" / "A"
length  = 8 lower-case hexadecimal digits
crc     = 8 lower-case hexadecimal digits
```

Literals are case sensitive. Each hexadecimal field is eight ASCII digits from `0123456789abcdef`, most significant digit first, including leading zeros. The first 13 bytes are ASCII. The final eight bytes are ASCII. The original length N is in bytes, 0 through 4,294,967,295 inclusive. A profile determines all other settings. A new alphabet, block size, rank order or trailer rule requires a new identifier. Reject unsupported identifiers. There is no version negotiation.

The input to a text API is the exact sequence of Unicode scalar values. A byte API MUST enforce strict [UTF-8](https://datatracker.ietf.org/doc/html/rfc3629#section-3). The UTF-8 representation has no BOM, separator between blocks, padding, terminator or newline. Never trim, fold case, repair malformed Unicode or normalize. Colon and hex digits are ordinary payload symbols. Parse by byte offsets, never by splitting the entire string on colons.

## Ordered groups

The normative [manifest](alphabets/v1.json) consists of ASCII JSON with a final LF. Its SHA-256 is `f65924dc761a17ef2c14c97080eb9d5e417a670468a2edad25653071aab5e822`. Each array contains decimal Unicode scalar values in increasing order. Use the committed list even if the host has different Unicode tables. All groups concatenate freely.

| ID | Group 1, one byte | Group 2, two bytes | Full input K | UTF-8 budget M |
|---|---|---|---:|---:|
| C | ascii, 92 | curated, 1,474 | 42 | 50 |
| W | ascii, 92 | wide, 1,888 | 27 | 32 |
| A | ascii, 92 | empty | 22 | 27 |

- `ascii` runs from U+0021 to U+007E inclusive with U+0022 and U+005C removed.
- `wide` runs from U+00A0 through U+07FF inclusive. This permits problematic scalars, including whitespace and combining marks. They are significant.
- `curated` retains members of `wide` whose Unicode 15.0 general category starts with L, N, P or S and whose single-scalar NFKC form is identical. The manifest resolves any ambiguity. Do not apply that transformation to input strings.

## Layout

Let a and b be the group counts. Compute exact integers D(0)=1, D(−1)=0 and D(m)=aD(m−1)+bD(m−2) for 1 through M. D counts strings and carries no probability model. Let T(r) be the least nonnegative m with D(m) ≥ 256^r. T(0)=0. Every profile also satisfies T(K)=M.

Divide N by K to obtain integer quotient q and remainder r. Concatenate q blocks of M bytes followed, only if r>0, by a block of T(r) bytes. The complete frame has exactly

```text
S = 13 + q*M + T(r) + 8
```

UTF-8 bytes. N=0 has no payload. Each block is independently valid UTF-8. A code point may never straddle blocks. Before allocating from N, enforce a local decoded-size limit and check S against the complete supplied byte count using checked or sufficiently wide arithmetic. Signed 64-bit arithmetic suffices for lengths. A streaming caller MUST supply a known size and the implementation MUST check actual EOF too. Limit the input before reading it into memory. The libraries use 16 MiB as the suggested default. A lower limit is valid, including zero.

## Mapping a block

For either kind of block let k denote its exact input width and m its exact output budget. Interpret the k bytes as one unsigned big-endian rank R, including leading zeros.

At each step group 1 precedes group 2. Inside a group each symbol precedes the next, with all possible suffixes for one symbol before the next symbol. Suffixes use the same order. A group that would exceed m is absent.

```text
Encode:
  while m > 0:
      boundary = a * D(m-1)
      if R < boundary:
          w = 1
      else:
          R -= boundary
          w = 2
      i, R = divmod(R, D(m-w))
      emit group[w][i] as UTF-8
      m -= w
  require R == 0

Decode:
  R = 0
  for each scalar in this block:
      find width w and zero-based index i in its one permitted group
      require w <= m
      if w == 2: R += a * D(m-1)
      m -= w
      R += i * D(m)
  require m == 0 and R < 256^k
  emit R in exactly k big-endian bytes
```

Unused ranks MUST fail. For example `~~` is in group 1 twice but exceeds the one-byte input range at cost two. Shortening such a rank modulo 256 would create aliases. Use arbitrary precision or an exact equivalent. Counts through M need at most 337 bits in UR1.

## Integrity and validation

Compute CRC-32/ISO-HDLC over the original bytes in order, excluding all framing. The reflected polynomial is `0xedb88320`, initial state `0xffffffff`, final XOR `0xffffffff`. For each byte XOR it into the low octet, then perform eight right shifts, XORing the polynomial after a shift if the old low bit was one. The check value for ASCII `123456789` is `cbf43926`. Empty input yields `00000000`. This is compatible with Go `crc32.ChecksumIEEE` and Python `zlib.crc32`. Comparison is mandatory. It covers the data only and provides no authentication.

Reject any mismatch in syntax, limit, byte count, group membership, block boundary, rank, trailer or checksum. This includes overlong UTF-8, continuation faults, surrogate code points, BOMs and trailing data. Report a failure even if a streaming consumer has already received provisional output. No decoder may silently discard bytes. Header inspection checks structural metadata and expected size only. A caller requiring content validation MUST verify or decode.

## Known answers

The table shows literal frames. The [51 shared vectors](tests/vectors/v1.json) pair lowercase binary hex with JSON strings. Parse JSON escapes before measuring or decoding.

| Input hex | Literal C frame |
|---|---|
| empty | `UR1C00000000:00000000` |
| 00 | `UR1C00000001:!!d202ef8d` |
| ff | `UR1C00000001:$jff000000` |
| 6869 | `UR1C00000002:$mOd8932aac` |
| 68656c6c6f | `UR1C00000005:H(*zo+3610a686` |

For `ff` the rank is 255. At cost two, `divmod(255,92)` gives index 2 and remainder 71. The two ASCII indices 2 and 71 produce `$j`. All three profiles have the same one-byte mapping. Their identifying headers still differ.

See [negative cases](tests/negative.py), [exact counts and tails](benchmarks/results/constraints.json) and the [reference](reference/codec.py).
