# Using UR1 with a text field

Choose C for exact Unicode storage. Always parse JSON before decoding the field. When starting from raw wire bytes, require valid UTF-8 at the application boundary. Encoded text may contain punctuation, right-to-left characters and visually confusable glyphs. Use parameter binding, a JSON serializer and binary file I/O.

## Python

Run from the project root. The reference has no runtime packages beyond Python's standard library.

```python
import json
import sqlite3
from reference import encode, decode, estimate_encoded_size

data = bytes(range(256))
s = encode(data, 'C')
assert len(s.encode('utf-8')) == estimate_encoded_size(len(data), 'C')
doc = json.dumps({'data': s}, ensure_ascii=False, separators=(',', ':')).encode()
assert decode(json.loads(doc)['data']) == data
print(len(data), len(s.encode()), len(doc))

db = sqlite3.connect(':memory:')
db.execute('CREATE TABLE files (payload TEXT NOT NULL)')
db.execute('INSERT INTO files VALUES (?)', (s,))
stored = db.execute('SELECT payload FROM files').fetchone()[0]
assert decode(stored, maximum=1024) == data
```

`inspect_header(s)` checks the frame layout. `verify(s)` checks the content. Catch `reference.CodecError` and inspect `.code` to distinguish invalid syntax, alphabet, rank, size, checksum and limit errors. Passing unsupported argument types is a programming error. The encoder accepts bytes or bytearray.

## JavaScript

Save this module in the project root or run it with `node --input-type=module` on stdin. Browser code can import the same relative module via an ordinary local module server. Ship both `index.mjs` and `alphabet.mjs` together.

```js
import { encode, decode, inspectHeader, estimateEncodedSize, verify } from './js/index.mjs'

const data = Uint8Array.from({ length: 256 }, (_, i) => i)
const s = encode(data)
const documentBytes = new TextEncoder().encode(JSON.stringify({ data: s }))
const parsed = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(documentBytes))
const recovered = decode(parsed.data, 1024)
if (recovered.length !== data.length || !data.every((x, i) => x === recovered[i])) {
  throw new Error('round trip failed')
}
console.log(estimateEncodedSize(data.length), inspectHeader(s).size, documentBytes.length, verify(s))
```

Use `Uint8Array` or Node Buffer for binary data. `decode` also accepts raw UTF-8 frame bytes and rejects invalid sequences. With string inputs, unpaired surrogates are invalid. `CodecError.code` describes validation failures. The limit is the maximum **decoded** size. JS string length counts UTF-16 code units. The original frame on disk must be measured via `TextEncoder` or `Buffer.byteLength`.

For a validated PNG, a browser can set `image.src` to `URL.createObjectURL(new Blob([recovered], {type: 'image/png'}))`. Revoke that URL after use. Verify the media type and handle untrusted file content appropriately. Browsers do not decode UR1 via a data URI.

## Go

Use `github.com/Habel2005/u8rank`. Before a tag exists, point a consuming module at this checkout with `go mod edit -replace=github.com/Habel2005/u8rank=/absolute/path/to/IMG`, then run `go get github.com/Habel2005/u8rank@v0.1.0`. Remove the replacement after release.

```go
package main

import (
    "bytes"
    "encoding/json"
    "fmt"
    ur "github.com/Habel2005/u8rank"
)

func main() {
    data := []byte("hello")
    s, err := ur.Encode(data, ur.DefaultProfile)
    if err != nil { panic(err) }
    var buf bytes.Buffer
    encoder := json.NewEncoder(&buf)
    encoder.SetEscapeHTML(false) // Only for a non-HTML transport.
    if err = encoder.Encode(s); err != nil { panic(err) }
    var field string
    if err = json.Unmarshal(buf.Bytes(), &field); err != nil { panic(err) }
    d, err := ur.Decode(field, ur.DefaultLimit)
    if err != nil || !bytes.Equal(data, d) { panic("round trip failed") }
    fmt.Println(len(s), buf.Len()-1) // Encoder.Encode adds one LF.
}
```

`EstimateEncodedSize(n, profile)` returns the complete UTF-8 length as int64. `InspectHeader(s, limit)` returns structural metadata. `Verify(s, limit)` returns nil on success. Use `errors.Is` with exported errors such as `ErrRank` and `ErrChecksum`. Streaming uses `EncodeStream(dst, src, inputLength, profile)` and `DecodeStream(dst, src, frameByteLength, decodedLimit)`. Both expect EOF after the specified data. Bound an open connection to a single frame with an appropriate reader and enforce the outer framing separately. Stage outputs until the call succeeds. The [tested streaming driver](../benchmarks/stream/main.go) illustrates file size discovery.

## Transport matrix

[Evidence](../benchmarks/results/transport.csv) includes a 120,013-byte seeded sample per profile. [Additional integration tests](../tests/interop.py) cover seven lengths per profile, and the full benchmark exercises serializers for each fixture.

| Path | Result and support |
|---|---|
| Exact UTF-8 file, CLI stdin/stdout, SQLite TEXT | Supported. Byte recovery and UTF-8 storage length checked locally. |
| JS stringify/parse, Python `ensure_ascii=False`, Go `SetEscapeHTML(false)` | Supported with two quote bytes per JSON scalar and no interior escapes on UR1 frames. |
| Python `ensure_ascii=True` | Reversible. C and W frequently lose their size advantage. |
| Go default Marshal | Reversible. Escapes `<`, `>` and `&`. Keep secure defaults for HTML embedding. |
| NFC, NFKC | Outside the contract. C and A survived the samples. W failed both. All 2,452,356 ordered C pairs were unchanged in each form under UCD 15.1. This is limited evidence about arbitrary strings and future versions. |
| NFD, NFKD | Outside the contract. C and W failed both. A survived. |
| Trimming | No change to well-formed test frames because the header and checksum have no edge whitespace. Never strip or accept added whitespace. |
| Case changes, hard wrapping | Unsupported. Failed all profiles. |
| XML/HTML escaping, percent encoding | Transformed strings failed directly. HTML escape/unescape and URL quote/unquote recovered the exact values when correctly reversed first. Raw markup and URL safety are outside scope. |
| Clipboard, manual retyping, messaging services, database collations, real Firebase, rendering recovered images | Not tested. Preserve exact scalar order and use a separate integration test. |

See [Go JSON](https://pkg.go.dev/encoding/json#Encoder.SetEscapeHTML), [Python JSON](https://docs.python.org/3.13/library/json.html) and [Unicode normalization forms](https://www.unicode.org/reports/tr15/). For storage choices see the [Firestore example](firebase_example.md).
