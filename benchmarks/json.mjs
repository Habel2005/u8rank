import fs from 'node:fs'
import assert from 'node:assert/strict'
import { decode } from '../js/index.mjs'

const [source, dir] = process.argv.slice(2)
const data = fs.readFileSync(source)
const out = {}
for (const name of fs.readdirSync(dir)) {
  const s = fs.readFileSync(dir + '/' + name, 'utf8')
  const json = JSON.stringify(s)
  const parsed = JSON.parse(json)
  assert.equal(parsed, s)
  if (['A', 'C', 'W', 'js-C', 'py-C'].includes(name)) {
    assert(data.equals(decode(parsed)))
    assert.equal(Buffer.byteLength(json), Buffer.byteLength(s) + 2)
  }
  out[name] = Buffer.byteLength(json)
}
console.log(JSON.stringify(out))
