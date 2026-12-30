# Firestore storage example

If a field accepts native binary, use a Bytes value. Firestore counts the byte length for that field value. A string field costs its UTF-8 byte count plus one. Other document and index costs still apply. [Storage size calculations](https://firebase.google.com/docs/firestore/storage-size#field-size)

| Representation for 600,000 input bytes | Stored field value bytes |
|---|---:|
| Native Bytes | 600,000 |
| UR1 C string | 714,308 |
| Padded Base64 string | 800,001 |

These are derived field sizes using the measured frame, without document metadata, field name or index entries. The two outer JSON quotes are part of a JSON transport, separate from the stored string. Encoding does not reduce write counts, grant more quota or establish a billing saving.

The documented document limit is 1,048,576 bytes and the maximum field value is 1,048,487 bytes. Both matter. For example, a 1 MiB binary input already exceeds the individual field limit, and encoding it as UR1 increases its size. [Firestore quotas](https://firebase.google.com/docs/firestore/quotas#collections_documents_and_fields)

## Local illustration

This in-memory example uses no credentials, Firestore project or network call. It models a text-only field and the alternative native representation.

```js
import { encode, decode } from './js/index.mjs'

const bytes = new Uint8Array(600000)
const mock = { native: bytes.slice(), text: encode(bytes) }
console.log(mock.native.byteLength, new TextEncoder().encode(mock.text).length + 1)
const recovered = decode(mock.text)
if (recovered.length !== bytes.length || !recovered.every((b, i) => b === bytes[i])) {
  throw new Error('round trip failed')
}
```

With the actual modular SDK, `Bytes.fromUint8Array(bytes)` constructs a native field value. Calling `.toUint8Array()` retrieves its byte representation. [Firebase Bytes API](https://firebase.google.com/docs/reference/js/firestore.bytes)

For an image already checked to be appropriate for rendering, decode into bytes and create a local Blob URL as shown in the [JavaScript example](interoperability.md). The codec never inspects or re-encodes the pixels.
