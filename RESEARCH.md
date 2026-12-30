# How much binary fits in a JSON string?

**The 20% target holds for UR1 C when the transport preserves literal UTF-8.** A 600,000-byte random input became 714,307 bytes including version, profile, length and CRC. With JSON quotes it used 714,309 bytes. This saves 85,693 wire bytes against the corresponding padded Base64 string. Turning on ASCII escaping for exactly the same value raised the total to 1,035,485 bytes.

The strongest general conclusion is a conditional recommendation. Use C for a text-only field when both ends can implement this format and preserve its scalars. Use a native byte value where possible. A fast standard encoder is often preferable when the transport is uncertain or throughput matters more.

[Measured tables and plots](benchmarks/results/REPORT.md) · [All observations](benchmarks/results/sizes.csv) · [Mathematical analysis](THEORY.md) · [Wire specification](SPEC.md)

## Initial hypotheses and tests

The study used the following hypotheses from the project brief. The reference, pilot and held-out stages were separated. Selection used exact counts and pilot data. Serializer and corpus results below are observations.

| Hypothesis | Criterion | Outcome |
|---|---|---|
| H1, representation | Mixed costs beat fixed printable ASCII and Base64 | Supported. Ideal C overhead is 18.9275% against 21.7683% even for 95 one-byte choices. |
| H2, size | Complete frames at most 20% larger for sufficiently large arbitrary data | Supported. The exact cutoff is 2,290 bytes for C and 1,470 for W. A fails. C misses the aspirational 19% at its selected block size. |
| H3, wire | Smaller direct JSON than Base64 with useful gains against denser competitors | Partially supported. C wins on the large random direct-JSON comparisons against external baselines. Repeated data, HTML escaping and ASCII-only output give counterexamples. |
| H4, symmetry | Both inverse identities, canonical frames and cross-language agreement | Supported by the interval proof, shared vectors, round trips, malformed cases and differential tests. A finite test suite cannot certify every implementation path. |
| H5, resources | Bounded working set and useful optimized throughput | Supported on this host. Streaming held process RSS near 4.3 MiB on the 2 MiB case. The Go standard Base64 implementation remains much faster. |
| H6, transport | A curated set improves portability at a density cost | Partially supported. Direct JSON needs no escapes and C survived sampled NFC and NFKC. Decomposition broke it. Manual and arbitrary service pipelines are outside the evidence. |
| H7, falsification | Withdraw unsupported claims or an equivalent design with no practical contribution | Applied. Universal superiority, a 10% guarantee, a 17% practical result and claims of mathematical novelty are rejected. The contribution is the tested profile, exact framing bound, independent implementations and comparative evidence. |

## Prior work

### Closest results

[Shannon's 1948 discrete noiseless channel](https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf) handles symbol durations and allowed transitions. UTF-8 cost replaces duration here. [Cover's 1973 enumerative source encoding](https://isl.stanford.edu/~cover/papers/transIT/0073cove.pdf) explains indexing a constrained set using completion counts. We invert that idea to turn a byte rank into a legal fixed-cost word. [Golin and Rote](https://www.cse.ust.hk/~golin/pubs/Huffman2.pdf) study prefix codes with unequal letter costs. Our message length is framed and all input blocks of a given width are represented.

The most directly overlapping count is [qntm's enumeration of JSON string literals](https://qntm.org/jsonstring). Its literal UTF-8 bins match the full-scalar calculation here. Related analyses cover [UTF-8 strings](https://qntm.org/utf) and [whole JSON documents](https://qntm.org/jsonutf). We need only one representation of each payload value. Extra spellings using JSON escape sequences do not survive parsing as distinct strings. The count and the general ranking strategy are prior art. A search of published materials and implementations is insufficient to establish priority or freedom to operate. The name U8Rank had no matching codec in the web search or npm lookup during this study. This was a collision check only.

[Arithmetic coding](https://web.stanford.edu/class/ee398a/handouts/papers/WittenACM87ArithmCoding.pdf) also partitions intervals. At the asymptotic root, assigning each individual symbol probability λ^(−width) normalizes the total. A finite-precision streaming variant would need renormalization, termination and canonical rejection rules. The present exact integer design meets the target without those new wire semantics. A constrained channel with forbidden pairs could instead track the previous state and precompute D(state,m) over outgoing transitions, as in Shannon's finite-state formulation.

### Practical encodings

| Family | Technique and relevance |
|---|---|
| [Base64 and Base64url](https://datatracker.ietf.org/doc/html/rfc4648#section-4) | Four six-bit symbols per three bytes, with a change of alphabet for URLs. Both baselines keep padding. Fast, ubiquitous, and the same size under both JSON policies. |
| [Ascii85 and Base85](https://docs.python.org/3/library/base64.html#base85-encodings), [RFC 1924](https://www.rfc-editor.org/rfc/rfc1924.txt), [Z85](https://rfc.zeromq.org/spec/32/) | Many alphabets share a four-to-five ratio. Ascii85 may abbreviate zero groups and require JSON escapes. We use Python's Git-style b85 with an unpadded final group. Z85 requires complete four-byte input groups. RFC 1924 itself describes a 128-bit address conversion. |
| [basE91](https://github.com/Equim-chan/base91) | Variable 13/14-bit grouping and a 91-symbol alphabet containing a quote. Quotes cost extra in JSON. The original [project site](https://base91.sourceforge.net/) was inaccessible during review. The tested implementation is identified below. |
| [Base92](https://github.com/thenoviceoof/base92) and printable Base94 | Alphabet choices, exceptional markers and packing rules vary. A radix using 94 printable characters will encounter quote or backslash if it uses all non-space graphic ASCII. UR1 A tests 92 literal-safe choices directly. The similarly named Base92 implementation uses different rules. |
| [Base122 article](https://blog.kevinalbs.com/base122) and [code](https://github.com/kevinAlbs/Base122) | Seven-bit groups. Six problematic values trigger paired UTF-8 output, with a special tail. This achieves about 14.29% raw expansion by allowing other ASCII controls. JSON has to escape many of those. |
| [Base2048](https://github.com/qntm/base2048), [Base32768](https://github.com/qntm/base32768), [Base65536](https://github.com/qntm/base65536) | Different targets include weighted social-media character limits, UTF-16 and UTF-32. Large alphabets can save characters yet spend more UTF-8 bytes. We measured all three, including UTF-16 code units. |
| [yEnc implementation](https://github.com/animetosho/node-yencode) | A byte-oriented Usenet transport with escaping of exceptional bytes. Arbitrary output bytes have no general valid UTF-8 guarantee. |
| [CBOR](https://datatracker.ietf.org/doc/html/rfc8949#section-3.1), [MessagePack](https://github.com/msgpack/msgpack/blob/master/spec.md) and [Firestore Bytes](https://firebase.google.com/docs/firestore/storage-size) | Byte strings or binary fields permit a different storage contract. They avoid the text conversion. No cloud service was involved. |

See also the [Unicode compression FAQ](https://www.unicode.org/faq/compression.html). The original size study omits compression for every contender. See the separate compression validation below. No sizes or prices for compressed network transports are inferred.

## Engineering decisions and experiments

1. **Reconstruct the alphabet.** The Unicode 15.0 category table and NFKC quick-check exclusions reproduced exactly the same 1,474 scalars as Python's 15.1.0 category and normalization APIs. [Recorded table hashes](benchmarks/results/unicode.txt) identify both inputs. Within this range individual quick-check exclusions gave the same selected list. The three implementations load frozen arrays.
2. **Verify an exact reference.** Python big integers, a small alphabet with exhaustive ranks, and all one- and two-byte inputs preceded optimization. [cProfile](benchmarks/results/profile.txt) put unranking first on the development fixture. The pilot also checked the [external baselines](benchmarks/results/pilot-baselines.txt), where columns are name, text bytes and JSON bytes.
3. **Choose the block.** [Pilot measurements](benchmarks/results/pilot.csv) cover 12 budgets from 6 to 1,024 in four alphabets. At 16,384 bytes of random input, C with M=50 used 19,505 payload bytes versus 19,509 at M=256 and 19,486 at M=1024. Corresponding Python encoding rates were 3.50, 2.23 and 0.89 MiB/s. The 50-byte design spends 19.0476% on full blocks. The 256-byte option spends 19.0698%. The few bytes saved at 1024 did not justify 6,889 or more bits of count precision. The wide 27-to-32 design fits 217-bit counts and was kept as a density experiment. The A control uses 22-to-27 blocks.
4. **Vary the restrictions.** A stricter set drops every individually NFD-changing scalar from C, leaving 1,142 two-byte choices and 19.6243% ideal overhead. Another removes `<`, `>` and `&` from the single-byte set, leaving 89 and 1,474 choices at 19.5758% ideal. In a [separate 65,536-byte experiment](benchmarks/results/constraints.json) the stricter 61-to-73 code used 78,429 payload bytes and survived all four sampled normalizations. The 56-to-67 alternative used 78,410 and emitted no HTML-sensitive triple members. These are unframed research variants. They increase working width and reduce the margin for framing. Neither is a registered profile. The latter is worth revisiting for services requiring Go's default escaping.
5. **Optimize without changing the wire format.** Rust and Cargo were absent. The installed Go toolchain provided checked slice access, explicit byte I/O, standard multiword intrinsics and a built-in fuzzer without adding production dependencies. Go big integers initialize the small tables. Six 64-bit limbs and a corrected quotient estimate replace generic division per emitted scalar. The [proof](THEORY.md) bounds the estimate. [Go microbenchmarks](benchmarks/results/paths.txt) used 4,096 C blocks, deterministic seed 7181, adaptive repetitions for 250 ms and five trials. Median raw encode rates were 12.18 MB/s for big integers and 60.14 MB/s for fixed limbs. Median decode rates were 35.24 and 119.33 MB/s. The fixed block loops allocated zero heap bytes per operation. API allocations, framing and I/O are separate. A precomputed ASCII product table raised median decode to 128.92 MB/s but required 51 × 92 × 48 = 225,216 additional bytes per profile for this layout. It remains test-only.
6. **Evaluate once the format is fixed.** No pilot samples appear in the final corpus. The [machine record](benchmarks/results/machine.json) gives exact content hashes for the measured codec and benchmark sources in this uncommitted workspace. The Go build uses default optimizations with `-trimpath`. No publication, service access or remote execution is part of reproduction.

## Measurement protocol

[Fixture generation](benchmarks/fixtures.py) creates 59 inputs, all synthetic and covered by the project license. See the [manifest](benchmarks/results/corpus.json) for raw SHA-256 and sizes. CPython's deterministic generator uses `seed*10000000+N` with seed labels 8311, 9173 and 48121. Three independent streams cover 100 KiB, 600,000 bytes and 600 KiB. The first includes zero through three bytes, each profile's boundaries, the 84-byte double block, intermediate sizes, 1 MiB and 2 MiB plus 17 bytes. Further fixtures include all-zero, all-FF, cycling byte sequences, UTF-8 prose, generated Python, JSON, XML, two small PDFs, ZIP archives and gradient/noise JPEG, WebP and PNG images. Generated media are useful for repeatability and byte recovery. Real photo collections and user files were excluded. Pillow and its native codec versions can affect regenerated image hashes.

A [second clean build and evaluation](benchmarks/results/reproduction.txt) regenerated the same 59 fixture hashes. All 773 rows matched in every non-timing field. The reported timings, throughput and memory use come from the first run.

The [runner](benchmarks/run.py) tests Go UR1 A/C/W and padded Go Base64, Python hex, padded Base64url and b85, plus five [Node baselines](benchmarks/node.mjs). The default C reference and JS are timed separately on three sizes. [Dependency versions and notices](THIRD_PARTY.md) identify each. All required baselines were available. Base92, a separate Base94 implementation, Adobe Ascii85, Z85, yEnc and compressed transport were survey or theoretical comparisons only.

- Each timed function is warmed once. Five batches follow, using up to 2,048 repetitions for small inputs, capped at 64 for Go UR1. The actual count and five per-call times in nanoseconds are in [sizes.csv](benchmarks/results/sizes.csv). MAD is median absolute deviation from the median. MiB/s uses original bytes for both directions. Empty-input rates and undefined ratios are blank. The raw control has no encoding operation.
- Durations exclude file I/O, setup, JSON work, hashing and equality checks in the final runner. They include the respective API's output construction. The Node Base122 adapter converts the library's byte array to a validated string and its decoded array to a buffer. Python b85 and Base64url return ASCII bytes. Differences in engines, native libraries, allocators, string representation and cache behavior prevent interpreting these as algorithm-only rankings. The Python block pilot times pre-split parts including Python list construction and equality comparison. Its separate setup time includes table construction.
- All text values were written to local files and measured by byte length. Code points and UTF-16 units are separate. Each baseline recovers exactly the same input, with byte equality and matching SHA-256. Python serializes a JSON string twice and verifies the parsed string in both modes. The direct parsed UR1 string is decoded back to bytes. JavaScript independently stringifies and parses every text file and decodes every UR1 result. Go tests default and HTML-escaping-disabled modes on its own outputs. JSON measurements include both quotes, no key or spaces, and exclude the Go encoder's record-ending LF.
- The three implementations also produced identical C frames on the 1,024, 600,000 and 2,097,169 byte samples. The full results contain 59 × 13 + 6 = 773 observations. The portable revision identifier is the SHA-256 of sorted path-to-digest JSON in [machine.json](benchmarks/results/machine.json).
- [Memory measurements](benchmarks/memory.py) use `wait4` peak process RSS on a fresh child. Each Go CLI and streaming direction has three independent trials at two sizes. Worker measurements for other codecs include runtime, other imported modules, and in some cases repeated trials and JSON serialization. They cannot isolate an encoder's memory use. Measurements reflect this Apple M2 with 8 GiB and macOS 26.0.1. No CPU pinning, guaranteed clock rate or extrapolation to other machines is assumed.

## What the results establish

For the 18 inputs of at least 100,000 bytes, C frame overhead ranged from 19.049% to 19.068%. Direct JSON savings versus Base64 ranged from 10.700% to 10.714%. At 600,000 random bytes, Go C encoded at 55.82 MiB/s and decoded at 107.92 MiB/s for seed 8311. Across the three seeds encoding ranged from 55.16 to 55.98 MiB/s and decoding from 107.24 to 107.92 MiB/s. Padded Go Base64 reached 1,485.92 and 2,218.20 MiB/s on the first sample. There is a significant CPU cost to the density gain.

The wide profile saves another 3,174 bytes on that input and encoded slightly faster there. Its wider Unicode range changed under NFC in the transport test. C trades that small size difference for fewer problematic symbols. A consistently avoids non-ASCII escaping, but it cannot meet the density gate. Native binary is the storage minimum among the fixed-size paths here. Streaming suits bounded memory. Buffered CLI decoding verifies the entire result before writing any bytes.

Base122 is an important counterexample to a broad win. It produced just 685,715 raw text bytes on the 600,000-byte random input, then grew to 1,365,109 JSON bytes. On 600,000 bytes of FF it needed only 685,717 JSON bytes. Base2048 encoded 600,000 zeros in 436,364 text bytes, yet used 1,074,713 on the random sample. Such distribution effects do not contradict the worst-case bound. For C the full frame length never depends on content, but optional serializer escapes do. On the random sample Go's default HTML escaping alone raised 714,309 direct JSON bytes to 804,829. Python's ASCII-only mode used 1,035,485. See [the complete report](benchmarks/results/REPORT.md).

## Correctness and open questions

The three suites exercise all 197,376 one- and two-byte combinations across profiles, 51 known answers, every tail, leading zeros, extreme ranks, invalid binary as source bytes and canonical re-encoding. [Go tests](u8rank_test.go) also include large files, stream length errors, damaged checksums and a 30,000-case mutation campaign. Of these, 25,989 failed validation and 4,011 accepted cases re-encoded identically. The generator deliberately repairs checksums for some new valid ranks. [Differential tests](paths_test.go) compared 36,000 blocks. All three language entry points rejected [179 shared malformed cases](tests/negative.py), including the first unused rank for every nonempty block width. See [test log](benchmarks/results/tests.txt), [race detector](benchmarks/results/race.txt) and [fuzz run](benchmarks/results/fuzz.txt). Fuzz execution counts vary with machine speed. No failure required a minimized reproducer.

[Transport observations](docs/interoperability.md) cover SQLite, local files, JSON and text transformations. Future work could formalize normalization closure, test a framed HTML-escape-resistant profile, and study compressed multi-record envelopes. No real Firebase database, third-party middleware or clipboard path was tested.

## Compression and browser validation

### Direct storage versus compressed transmission

The follow-up [runner](benchmarks/transport.py) independently generated three seeded 600,000-byte streams and six synthetic image files. It compressed each complete JSON string including quotes with no object wrapper or trailing LF. Python emitted literal Unicode with ensure_ascii=False. Every representation was decoded and compared, and each compressed body was decompressed to the same JSON bytes. File headers, HTTP headers, TLS, caching, and dictionaries shared across messages are outside the network model. Image file bytes themselves are retained intact.

The reported gzip pair reproduced exactly. Seed 8311 gave the following observations. Times are median compression milliseconds across five synchronous calls after one warmup, excluding JSON generation, file I/O, process startup and decompression. The settings were CPython 3.13.2 gzip level 6, mtime 0, zlib 1.2.12 and Node 24.23.0 Brotli 1.2.1, generic mode, quality 5, window 22. Runtime differences preclude general speed rankings.

| Codec | Text bytes | JSON bytes | gzip bytes | gzip ms | Brotli bytes | Brotli ms |
|---|---:|---:|---:|---:|---:|---:|
| Base64 | 800,000 | 800,002 | 606,027 | 22.48 | 601,624 | 4.47 |
| Base85 | 750,000 | 750,002 | 609,570 | 16.03 | 609,106 | 4.19 |
| basE91 | 737,845 | 743,788 | 613,792 | 16.15 | 613,884 | 4.10 |
| UR1 C | 714,307 | 714,309 | 652,211 | 14.90 | 650,101 | 3.92 |

![Relative savings for the first random input and larger image of each type](benchmarks/results/compression.png)

The direct JSON saving was 85,693 bytes. gzip reversed it to a 46,184-byte penalty and Brotli to a 48,477-byte penalty. Base64 beat UR1 after each compressor on all nine files, including both images per format. The 100-byte PNG also cost more under UR1 even before compression. On that tiny fixture Base85 won gzip and basE91 won Brotli. [All 36 rows with raw trials](benchmarks/results/compression.csv) · [Settings](benchmarks/results/compression.json)

The information in the original bytes is unchanged. Base64 emits a predictable alphabet with about six bits per byte on random input. A byte-oriented entropy coder can remove much of the two-bit redundancy. UR1 uses more distinct byte values, and some of its structure depends on UTF-8 lead and continuation relationships and the remaining block budget. A general compressor does not have the UR1 decoder's exact model. On this fixture gzip removed 193,975 Base64 bytes versus 62,098 UR1 bytes. The measurements describe these compressors and settings, without implying an unavoidable compressed-size disadvantage. For bandwidth decisions measure the actual application envelope. H3 holds for literal UTF-8 in the stated setting and fails as a general compressed transport recommendation.

### Browser JPEG storage

The [standalone gallery](docs/images.html) creates 100 deterministic 240 × 160 Canvas drawings and exports JPEG at 0.82 quality. It accepts those native Base64 data URLs directly or restores identical JPEG bytes from UR1 C and uses image/jpeg Blob URLs. Equality is tested before timing. No original pixel equality is implied across lossy JPEG generation. [Raw Chrome 159.0.8154.113 observations](benchmarks/results/browser.json) were captured offline on the same M2 host with [this test](benchmarks/browser.cjs).

| Images | JPEG bytes | Base64 URL bytes | C bytes | URL ready ms | C ready ms | Estimated RGBA MiB |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 30,831 | 41,346 | 36,920 | 0.10 | 4.00 | 1.46 |
| 50 | 158,083 | 211,998 | 189,272 | 1.20 | 22.80 | 7.32 |
| 100 | 318,071 | 426,540 | 380,807 | 3.00 | 46.50 | 14.65 |

Storage counts UTF-8 including the data URL prefix or complete frame. A real store must also track MIME type for UR1 if unknown. Each series uses a warmup and three timed trials in alternating order. Medians include source preparation, DOM insertion, image.decode() and yields every five images. They exclude Canvas generation, encoding, storage I/O and guaranteed screen paint. Reused URLs can benefit from Chrome caching while each Blob gets a fresh URL. This measures a warm gallery workflow, not isolated JPEG decoder speeds or a cold load.

RGBA estimates assume four bytes per pixel per image. Chrome's precise JS heap counter at 100 images had median end readings of 15.00 MiB for data URLs and 14.13 MiB for UR1. Both representations were resident, collection varied, and native pixel buffers, GPU allocations and Blob storage may be excluded. No memory advantage follows. The lazy mode observes visibility and revokes URLs on exit, reset and page exit. Chrome tests verified offscreen release and zero active URLs after cleanup. URL revocation does not force garbage collection.

The JS codec is synchronous. Promise-based image decoding still leaves byte conversion on the main thread. The example yields between batches. For large collections, bound concurrency and move conversion into a worker if interaction latency matters. Prefer ordinary image URLs or stored binary when available. Consider UR1 when the storage quota measures raw UTF-8 and lazy decoding is affordable.
