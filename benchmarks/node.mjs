import fs from 'node:fs'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import b91 from 'node-base91'
import b122 from './vendor/base122/base122.js'
import * as b2048 from 'base2048'
import * as b32768 from 'base32768'
import * as b65536 from 'base65536'

const [source, dir, only] = process.argv.slice(2)
const codecs = {
  base91: b91,
  base122: {
    encode: bytes => new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(Buffer.from(b122.encode(bytes))),
    decode: s => Buffer.from(b122.decode(s))
  },
  base2048: b2048, base32768: b32768, base65536: b65536
}
if (only === 'js-C') codecs[only] = await import('../js/index.mjs')

const input = fs.readFileSync(source)
const loops = Math.max(1, Math.ceil(2048 / Math.max(1, input.length)))
function time (fn) {
  let value = fn()
  const samples = []
  for (let i = 0; i < 5; i++) {
    const start = process.hrtime.bigint()
    for (let j = 0; j < loops; j++) value = fn()
    samples.push(Number(process.hrtime.bigint() - start) / loops)
  }
  return [value, samples]
}
const results = {}
for (const [name, api] of Object.entries(codecs)) {
  if (only && only !== name) continue
  const [s, enc] = time(() => api.encode(input))
  const [data, dec] = time(() => api.decode(s))
  assert(input.equals(data))
  const json = JSON.stringify(s)
  assert(input.equals(api.decode(JSON.parse(json))))
  fs.writeFileSync(dir + '/' + name, s)
  results[name] = {
    enc, dec, json: Buffer.byteLength(json), units: s.length,
    hash: createHash('sha256').update(data).digest('hex'), loops,
    rssKiB: process.resourceUsage().maxRSS
  }
}
console.log(JSON.stringify(results))
