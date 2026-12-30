# U8Rank

**Reversible binary-to-text encoding for exact UTF-8 fields.** The default profile packs 42 arbitrary bytes into 50 UTF-8 payload bytes and adds 21 bytes per message for metadata and CRC-32. A 600,000-byte random file became **714,307 bytes**, 10.71% smaller than padded Base64. No compression or file-specific format is involved.

[Try the offline file lab](docs/demo.html) · [Read the research](RESEARCH.md) · [Explore all measurements](benchmarks/results/REPORT.md) · [Implement the format](SPEC.md)

```text
binary bytes → integer ranks → weighted codebook → UTF-8 string
                                                       ↓
exact bytes  ← length + CRC  ← recovered ranks ← parsed blocks
```

A one-byte character and a two-byte character have different storage costs. U8Rank counts the legal suffixes that fit the remaining **bytes** and uses those counts to choose each character. The decoder reverses those choices. Every frame contains a version, profile, original length, payload and checksum. This experimental format requires a matching decoder.

Use C when a system requires text and preserves Unicode exactly. Prefer a native byte field when one exists. Keep Base64 for simple interoperability, very small values or high throughput. Raw UR1 text is unsuitable for unescaped shell commands, markup, URLs or filenames. It provides no encryption or authentication.

## Try it locally

Download [demo.html](docs/demo.html) with GitHub’s **Download raw file** button, then open it locally in a modern browser. It includes the complete JavaScript codec and a generated 4 KiB sample. You can load a file up to 4 MiB, compare sizes, switch profiles and save the verified bytes. All processing is local.

For the CLI, use Go 1.22 or newer. The Go module has no third-party dependencies. From a fresh clone, use these commands with unused output filenames.

```sh
git clone https://github.com/Habel2005/u8rank.git
cd u8rank
make build
printf 'hello' | bin/u8rank encode | bin/u8rank decode
bin/u8rank encode go.mod -o example.ur1
bin/u8rank inspect example.ur1
bin/u8rank verify example.ur1
bin/u8rank decode example.ur1 -o recovered.bin
cmp go.mod recovered.bin
bin/u8rank capacity --profile C --size 600000
bin/u8rank compare --input go.mod
bin/u8rank benchmark --dataset go.mod
```

The quick benchmark times a single local file. Use the full harness below for research comparisons. Input defaults to stdin, output to stdout. No newline is added to an encoded frame. File output uses exclusive creation. Set `--limit` in binary bytes to change the CLI's default 16 MiB cap. The CLI buffers whole files so a failed decode emits no data. Only the Go library exposes known-length streaming. The single-file benchmark and capacity command accept `--profile`. Decode reads it from the frame. Inspection validates layout, and verification checks all bytes.

### Libraries

```python
from reference import encode, decode, estimate_encoded_size

data = b'\x00hello\xff'
text = encode(data)
assert len(text.encode('utf-8')) == estimate_encoded_size(len(data))
assert decode(text) == data
```

```js
import { encode, decode } from './js/index.mjs'
const s = encode(Uint8Array.of(0, 255, 1))
const bytes = decode(JSON.parse(JSON.stringify(s)))
console.log(new TextEncoder().encode(s).length, bytes)
```

```go
s, err := u8rank.Encode(data, u8rank.DefaultProfile)
if err != nil { return err }
recovered, err := u8rank.Decode(s, u8rank.DefaultLimit)
```

See the [complete examples and compatibility matrix](docs/interoperability.md) for error handling, header APIs, streaming, local SQLite, JSON and browser images. The [Firestore example](docs/firebase_example.md) separates storage bytes from transport bytes.

## Measured comparison

The table uses one held-out 600,000-byte random input, seed 8311. JSON includes the two quotes. Every row round-tripped and was compared byte for byte. Each UR1 row includes the header, tail and CRC.

| Format | UTF-8 text bytes | Direct JSON bytes | ASCII-only JSON bytes |
|---|---:|---:|---:|
| **UR1 C, curated** | **714,307** | **714,309** | 1,035,485 |
| UR1 W, wide | 711,133 | 711,135 | 1,077,923 |
| UR1 A, printable ASCII | 736,385 | 736,387 | 736,387 |
| Base64 | 800,000 | 800,002 | 800,002 |
| Base85 | 750,000 | 750,002 | 750,002 |
| basE91 | 737,845 | 743,788 | 743,788 |
| Base122 | 685,715 | 1,365,109 | 1,514,148 |

The C frame contains 634,013 Unicode code points on this sample. Counting those would understate storage by 80,294 bytes. Python `ensure_ascii=False` and JS `JSON.stringify` preserved the size advantage. Go's default HTML escaping raised JSON to 804,829 bytes. For non-HTML JSON, `SetEscapeHTML(false)` gave the direct result. The wire representation matters as much as the alphabet.

Go C encoded at **55.82 MiB/s** and decoded at **107.92 MiB/s** on this input. Go Base64 ran at 1,485.92 and 2,218.20 MiB/s. These are medians of five trials on one Apple M2. The streaming driver used 4.28 and 4.30 MiB median peak RSS on a 2,097,169-byte file. [Detailed results](benchmarks/results/REPORT.md) include three other Unicode encodings, dispersion data links and resource caveats.

| Profile | Input → payload bytes | Ideal overhead | Full-block overhead | Complete frame ≤20% for every input from |
|---|---|---:|---:|---:|
| C | 42 → 50 | 18.9275% | 19.0476% | 2,290 bytes |
| W | 27 → 32 | 18.1361% | 18.5185% | 1,470 bytes |
| A | 22 → 27 | 22.6324% | 22.7273% | Never |

C uses 92 single-byte and 1,474 curated two-byte scalars. W allows additional formatting, combining and whitespace characters. Treat it as a density experiment. A avoids non-ASCII code points. C at 1 KiB still costs 21.19% overhead. Empty input uses 21 bytes. The [size proof](THEORY.md) includes tail effects, the 2,500-byte cutoff for C with JSON quotes, and a worked toy example.

![Size, serializer costs, throughput and packing efficiency](benchmarks/results/measurements.png)

## Reproduce the study

The test suite uses Go, Python 3.13 and Node 24. The measured versions were Go 1.26.3, CPython 3.13.2 and Node 24.23.0. The optional study harness also needs Pillow, Matplotlib and four pinned npm packages. Installation is the only stage that typically needs a network connection. The memory runner targets macOS or Linux.

```sh
make test
make fuzz
python3.13 -m venv .venv
.venv/bin/python -m pip install -r benchmarks/requirements.txt
npm ci --prefix benchmarks --ignore-scripts --no-audit --no-fund
make benchmark PYTHON=.venv/bin/python
```

`make benchmark` regenerates fixtures, pilot timings, exact counts, alternative designs, the comparison CSV, process memory samples, charts and [report](benchmarks/results/REPORT.md). It replaces the local benchmark outputs. Use a separate checkout to keep the published measurements intact. Timings vary. A change in native image libraries can also change fixture bytes, so compare [fixture hashes](benchmarks/results/corpus.json) before comparing runs. The [study](RESEARCH.md) describes setup, rejected alternatives, competing codecs and hypothesis verdicts.

A [second run in a clean copy](benchmarks/results/reproduction.txt) matched all 59 input hashes and all 773 rows outside timing fields. To compare two completed result directories, run `python3.13 scripts/compare_runs.py FIRST SECOND` on the same software stack.

### Additional checks from the project root

```sh
python3.13 reference/math_model.py
python3.13 scripts/freeze.py
PYTHONPATH=. python3.13 tests/reference_test.py
node js/test.mjs
go test -race ./...
python3.13 scripts/demo.py
```

The frozen manifest is checked by default. To independently repeat the Unicode comparison, place the official [UnicodeData.txt](https://www.unicode.org/Public/15.0.0/ucd/UnicodeData.txt) and [DerivedNormalizationProps.txt](https://www.unicode.org/Public/15.0.0/ucd/DerivedNormalizationProps.txt) files in one directory and point `python3.13 scripts/freeze.py --ucd DIRECTORY` at it. Production builds use only the committed list.

## Project guide

- [Theory](THEORY.md), [specification](SPEC.md), [alphabet](alphabets/v1.json), [known answers](tests/vectors/v1.json)
- [Go library](u8rank.go), [optimized block arithmetic](book.go), [CLI](cmd/u8rank/main.go), [Python](reference/codec.py), [JS](js/index.mjs)
- [Prior art and methodology](RESEARCH.md), [raw results](benchmarks/results/sizes.csv), [test run](benchmarks/results/tests.txt), [security and limits](SECURITY.md)
- [MIT license](LICENSE), [third-party notices](THIRD_PARTY.md), [release history](CHANGELOG.md)

U8Rank is an independent implementation of established enumerative coding principles. It has no official standards status.
