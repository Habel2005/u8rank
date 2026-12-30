import fs from 'node:fs'
import assert from 'node:assert/strict'
import { CodecError, encode, decode, inspectHeader, estimateEncodedSize, verify } from './index.mjs'

let count = 0
function check (data, p) {
  const text = encode(data, p)
  const utf8 = new TextEncoder().encode(text)
  assert.equal(estimateEncodedSize(data.length, p), utf8.length)
  assert.equal(inspectHeader(text).length, data.length)
  const json = JSON.stringify(text)
  assert.equal(Buffer.byteLength(json), utf8.length + 2)
  assert.deepEqual(decode(JSON.parse(json)), data)
  assert.equal(encode(decode(utf8), p), text)
  count++
  return text
}
const vectors = JSON.parse(fs.readFileSync(new URL('../tests/vectors/v1.json', import.meta.url)))
for (const v of vectors) assert.equal(check(Uint8Array.from(Buffer.from(v.hex, 'hex')), v.profile), v.text)
for (const p of 'ACW') {
  for (let i = 0; i < 65536; i++) {
    if (i < 256) check(Uint8Array.of(i), p)
    check(Uint8Array.of(i >> 8, i), p)
  }
  for (let n = 0; n < 145; n++) {
    check(Uint8Array.from({ length: n }, (_, i) => i * 177 + n), p)
    check(new Uint8Array(n).fill(255), p)
  }
}
const s = encode(Uint8Array.of(0))
for (const bad of [s + ' ', s.slice(1), 'UR1Cffffffff:00000000', s.replace('!!', '~~'),
  s.replace('!!', '!\ud800'), s.replace('!!', '!"'), s.replace('!!', '##'), s.replace('1C', '2C'),
  s.replace('1C', '1Z'), s.replace('00000001', '0000000A'), Buffer.concat([Buffer.from([239,187,191]), Buffer.from(s)]),
  Buffer.concat([Buffer.from(s.slice(0, 13)), Buffer.from([192, 128]), Buffer.from(s.slice(-8))])]) {
  assert.throws(() => decode(bad), CodecError)
  assert.equal(verify(bad), false)
}
assert(!verify(s, 0))
assert(verify(s))
assert.throws(() => estimateEncodedSize(2 ** 32), CodecError)
const split = encode(new Uint8Array(43))
assert(!verify(split.slice(0, 62) + '¢' + split.slice(64)))
console.log('JS complete', { count, vectors: vectors.length })
