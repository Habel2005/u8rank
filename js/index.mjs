// Portable UR1 implementation. No Node APIs, local Unicode data or dependencies.
import chars from './alphabet.mjs'

export const defaultLimit = 16 * 1024 * 1024
const max = 0xffffffff
const utf8 = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true })
const hex = n => n.toString(16).padStart(8, '0')
export class CodecError extends Error {
  constructor (code) {
    super('u8rank: ' + code)
    this.code = code
  }
}
function fail (code) { throw new CodecError(code) }
function limit (n, bound) {
  if (!Number.isSafeInteger(n) || !Number.isSafeInteger(bound) ||
      n < 0 || n > bound || bound > max) fail('limit')
}
function make (wide, m) {
  const counts = [1n]
  const tail = [0]
  const index = new Int16Array(2048).fill(-1)
  for (const group of [chars.ascii, wide]) {
    group.forEach((cp, i) => { index[cp] = i })
  }
  for (let i = 1; i <= m; i++) {
    const value = 92n * counts[i - 1] + BigInt(wide.length) * (counts[i - 2] ?? 0n)
    counts.push(value)
    while (value >= 1n << BigInt(8 * tail.length)) tail.push(i)
  }
  return { wide: [...wide], ascii: [...chars.ascii], m, counts, tail, index, k: tail.length - 1 }
}
const books = new Map([['A', make([], 27)], ['C', make(chars.curated, 50)], ['W', make(chars.wide, 32)]])
function get (profile) { return books.get(profile) ?? fail('profile') }

const table = Uint32Array.from({ length: 256 }, (_, i) => {
  for (let j = 0; j < 8; j++) i = (i >>> 1) ^ ((i & 1) ? 0xedb88320 : 0)
  return i
})
function crc (data) {
  let c = -1
  for (const byte of data) c = (c >>> 8) ^ table[(c ^ byte) & 255]
  return hex(~c >>> 0)
}
export function estimateEncodedSize (n, profile = 'C') {
  limit(n, max)
  const b = get(profile)
  return 21 + Math.floor(n / b.k) * b.m + b.tail[n % b.k]
}

export function encode (data, profile = 'C') {
  if (!(data instanceof Uint8Array)) throw new TypeError('expected Uint8Array')
  limit(data.length, max)
  const b = get(profile)
  const out = ['UR1' + profile + hex(data.length) + ':']
  const codes = new Uint16Array(b.m)
  for (let i = 0; i < data.length;) {
    const k = Math.min(b.k, data.length - i)
    let r = 0n
    for (let j = 0; j < k; j++) r = (r << 8n) | BigInt(data[i++])
    let used = 0
    for (let m = b.tail[k]; m;) {
      const span = 92n * b.counts[m - 1]
      const wide = r >= span
      if (wide) r -= span
      m -= wide ? 2 : 1
      const digit = r / b.counts[m]
      codes[used++] = (wide ? b.wide : b.ascii)[Number(digit)]
      r %= b.counts[m]
    }
    out.push(String.fromCharCode(...codes.subarray(0, used)))
  }
  out.push(crc(data))
  return out.join('')
}

function asText (bytes) {
  try { return utf8.decode(bytes) } catch { fail('utf8') }
}
function parse (value, maximum) {
  const binary = value instanceof Uint8Array
  if (!binary && typeof value !== 'string') throw new TypeError('expected string or Uint8Array')
  if (value.length < 21) fail('size')
  const head = binary ? asText(value.subarray(0, 13)) : value.slice(0, 13)
  if (head.length !== 13 || !/^UR1[ACW][0-9a-f]{8}:$/.test(head)) fail('header')
  const profile = head[3]
  const length = parseInt(head.slice(4, 12), 16)
  limit(length, maximum)
  const size = estimateEncodedSize(length, profile)
  if (value.length > size || (binary && value.length !== size)) fail('size')
  const s = binary ? asText(value) : value
  const crc = s.slice(-8)
  if (!/^[0-9a-f]{8}$/.test(crc)) fail('checksum')
  // Every permitted scalar is one UTF-16 unit and one or two UTF-8 bytes.
  let bytes = s.length
  for (let i = 13; i < s.length - 8; i++) {
    const cp = s.charCodeAt(i)
    if (cp >= 2048) fail('alphabet')
    if (cp >= 128) bytes++
  }
  if (bytes !== size) fail('size')
  return { s, header: { profile, length, size, crc } }
}
export function inspectHeader (value, maximum = defaultLimit) {
  return parse(value, maximum).header
}

export function decode (value, maximum = defaultLimit) {
  const { s, header } = parse(value, maximum)
  const b = get(header.profile)
  const data = new Uint8Array(header.length)
  let offset = 13
  for (let i = 0; i < data.length;) {
    const k = Math.min(b.k, data.length - i)
    let r = 0n
    for (let m = b.tail[k]; m;) {
      const cp = s.charCodeAt(offset++)
      const digit = b.index[cp]
      if (digit < 0 || digit === undefined) fail('alphabet')
      if (cp >= 128) {
        if (m < 2) fail('boundary')
        r += 92n * b.counts[m - 1]
        m -= 2
      } else m--
      r += BigInt(digit) * b.counts[m]
    }
    for (let j = k - 1; j >= 0; j--) {
      data[i + j] = Number(r & 255n)
      r >>= 8n
    }
    if (r !== 0n) fail('rank')
    i += k
  }
  if (offset !== s.length - 8) fail('size')
  if (crc(data) !== header.crc) fail('checksum')
  return data
}
export function verify (value, maximum = defaultLimit) {
  try { decode(value, maximum); return true } catch (error) {
    if (error instanceof CodecError) return false
    throw error
  }
}
