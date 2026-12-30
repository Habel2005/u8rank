# U8Rank

A reversible binary-to-text codec for **uncompressed, exact UTF-8 fields**. The default profile turns 42 bytes into 50 UTF-8 payload bytes and adds 21 bytes per message. For all inputs of 2,290 bytes or more, the complete frame stays within 20% overhead.

[Offline demo](docs/demo.html) · [Image experiment](docs/images.html) · [Wire specification](SPEC.md) · [Research](RESEARCH.md) · [Release checklist](RELEASE.md)

## When to use it

Use U8Rank when a system requires text, preserves Unicode exactly, and both ends can run the decoder. Use native bytes when possible. For compressed HTTP responses, small values or maximum interoperability, start with Base64.

Measured bytes for the same 600,000-byte random input, including both JSON quotes where applicable

| Format | Text | Direct JSON | gzip JSON | Brotli JSON |
|---|---:|---:|---:|---:|
| Base64 | 800,000 | 800,002 | **606,027** | **601,624** |
| Base85 | 750,000 | 750,002 | 609,570 | 609,106 |
| basE91 | 737,845 | 743,788 | 613,792 | 613,884 |
| U8Rank C | **714,307** | **714,309** | 652,211 | 650,101 |

U8Rank saved **10.71%** against Base64 in direct JSON. After gzip it cost **7.62% more**. Base64's small alphabet compresses well. A shorter UTF-8 string can still contain byte patterns that cost more to compress. [See settings and timings](RESEARCH.md#compression-and-browser-validation).

![Relative sizes before and after compression](benchmarks/results/compression.png)

## Try it

Download [demo.html](docs/demo.html) using GitHub's raw file download button and open it locally. Drop a file up to 4 MiB. The page compares Base64 and UR1, shows how the first block packs symbols, previews JPEG, PNG and WebP and verifies the recovered bytes. All processing stays in the browser.

### Build from the candidate checkout

Use Go 1.22 or newer. No third-party production dependencies are needed.

```sh
make build
bin/u8rank encode go.mod -o example.ur1
bin/u8rank inspect example.ur1
bin/u8rank verify example.ur1
bin/u8rank decode example.ur1 -o recovered.bin
cmp go.mod recovered.bin
bin/u8rank compare --input go.mod
bin/u8rank benchmark --dataset go.mod
bin/u8rank capacity --profile C --size 600000
```

The CLI accepts stdin and stdout and refuses to overwrite existing files. Use `--limit` to adjust the default 16 MiB binary limit. The Go library supports known-length streams. Stage streamed output until validation succeeds.

### Install from GitHub

These commands require repository access and the v0.1.0 tag. For a private checkout configure Git authentication and set GOPRIVATE=github.com/Habel2005/u8rank. For local consumption now, see the [Go integration guide](docs/interoperability.md#go).

```sh
go install github.com/Habel2005/u8rank/cmd/u8rank@v0.1.0
# In a consuming Go module
go get github.com/Habel2005/u8rank@v0.1.0
```

```go
import ur "github.com/Habel2005/u8rank"

func roundTrip(data []byte) ([]byte, error) {
    s, err := ur.Encode(data, ur.DefaultProfile)
    if err != nil { return nil, err }
    return ur.Decode(s, ur.DefaultLimit)
}
```

### Python and JavaScript from the project root

```python
from reference import encode, decode, estimate_encoded_size
raw = b'\x00hello\xff'
s = encode(raw)
assert len(s.encode('utf-8')) == estimate_encoded_size(len(raw))
assert decode(s) == raw
```

```js
import { encode, decode } from './js/index.mjs'
const s = encode(Uint8Array.of(0, 255, 1))
const bytes = decode(JSON.parse(JSON.stringify(s)))
console.log(new TextEncoder().encode(s).length, bytes)
```

## How it works

```text
bytes → integer rank → fixed UTF-8 byte budget → frame → reconstructed rank → bytes
```

The encoder counts the legal endings after each possible character, then chooses the range containing the input rank. This applies [established enumerative coding](THEORY.md). Each frame includes a version, profile, length and CRC-32. The CRC detects accidental corruption and offers no authentication.

| Profile | Full block | Ideal overhead | Full-block overhead | Use |
|---|---:|---:|---:|---|
| C | 42 → 50 | 18.9275% | 19.0476% | Curated default |
| W | 27 → 32 | 18.1361% | 18.5185% | Density experiment with problematic scalars |
| A | 22 → 27 | 22.6324% | 22.7273% | Printable ASCII control |

The measured C frame had 634,013 characters but 714,307 UTF-8 bytes. ASCII-only JSON expanded it to 1,035,485 bytes. Go's default HTML escaping used 804,829. Avoid normalization, rewrapping and unescaped insertion into markup, URLs or commands. See [transport tests](docs/interoperability.md) and [security limits](SECURITY.md).

On the Apple M2 test host, Go C encoded and decoded the random fixture at 55.82 and 107.92 MiB/s. Go Base64 reached 1,485.92 and 2,218.20 MiB/s. [Full benchmark report](benchmarks/results/REPORT.md) · [Raw data](benchmarks/results/sizes.csv)

## Reproduce

Use Go, Python 3.13 and Node 24. Only benchmarks need the extra dependencies. Benchmark targets replace local result files. Use a separate checkout to retain the original run.

```sh
make test
make fuzz
go test -race ./...
python3.13 -m venv .venv
.venv/bin/python -m pip install -r benchmarks/requirements.txt
npm ci --prefix benchmarks --ignore-scripts --no-audit --no-fund
make compression PYTHON=.venv/bin/python
make benchmark PYTHON=.venv/bin/python
```

The full benchmark includes compression. [Browser checks and release builds](RELEASE.md) run separately. [Original reproduction](benchmarks/results/reproduction.txt) matched 773 rows outside timing fields.

[Alphabet](alphabets/v1.json) · [Known answers](tests/vectors/v1.json) · [Prior art](RESEARCH.md#prior-work) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY.md)
