// Runs the plugin's own workflow script where the session has no Workflow tool: the script itself is not changed.
// Each agent() call becomes a task file; the session gives the task files to its own agents, whose answers this
// script reads on the next call. usage:
//   node flow.mjs <run.js> <work dir>
// exit 3: tasks wait, one line each (<work dir>/tasks/<key>.md); have each done, then the same call again.
// exit 0: done: <work dir>/result.json (what the workflow returned) and <work dir>/journal.jsonl (for track.py sync).
import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import { fileURLToPath } from 'node:url'

const [run, dir] = process.argv.slice(2)
const plugin = path.dirname(path.dirname(fileURLToPath(import.meta.url)))
if (!run || !dir) { console.error('usage: node flow.mjs <run.js> <work dir>'); process.exit(2) }
for (const d of ['tasks', 'answers']) fs.mkdirSync(path.join(dir, d), { recursive: true })
for (const f of fs.readdirSync(path.join(dir, 'tasks'))) fs.unlinkSync(path.join(dir, 'tasks', f))  // an earlier call's
const journal = [], waiting = [], bad = [], logs = []
const seen = {}

// The schema's own words, checked as far as an answer can break the workflow: the type, required keys, enums, items.
function fault(value, schema, at = 'answer') {
  if (!schema || typeof schema !== 'object') return ''
  const type = Array.isArray(value) ? 'array' : value === null ? 'null' : typeof value
  const want = schema.type && [].concat(schema.type)
  const fits = t => t === type || (t === 'integer' && Number.isInteger(value))
  if (want && !want.some(fits)) return `${at}: ${type}, not ${want}`
  if (schema.enum && !schema.enum.includes(value)) {
    return `${at}: ${JSON.stringify(value)} is none of ${schema.enum.join(', ')}`
  }
  if (type === 'object') {
    for (const k of schema.required || []) if (!(k in value)) return `${at}: no "${k}"`
    const keys = schema.properties || {}
    for (const [k, v] of Object.entries(value)) {
      if (!(k in keys) && schema.additionalProperties === false) return `${at}: "${k}" is no key of it`
      const f = k in keys ? fault(v, keys[k], `${at}.${k}`) : ''
      if (f) return f
    }
  }
  if (type === 'array' && schema.items) {
    for (const [i, v] of value.entries()) {
      const f = fault(v, schema.items, `${at}[${i}]`)
      if (f) return f
    }
  }
  return ''
}

function role(type) {
  const name = String(type || '').replace(/^cenk-jobs:/, '')
  const file = path.join(plugin, 'agents', name + '.md')
  if (!name || !fs.existsSync(file)) return { name: name || 'agent', body: '', model: '' }
  const text = fs.readFileSync(file, 'utf8')
  const front = (text.match(/^---\n([\s\S]*?)\n---\n/) || ['', ''])
  const body = text.slice(front[0].length).replaceAll('${CLAUDE_PLUGIN_ROOT}', plugin).trim()
  return { name, model: (front[1].match(/^model: (.*)$/m) || [])[1] || '', body }
}

// An answer without a schema: a JSON string, or the file's own text.
function plain(raw) {
  try {
    const v = JSON.parse(raw)
    return typeof v === 'string' ? v : raw
  } catch {
    return raw
  }
}

const agent = (prompt, opts = {}) => {
  const asked = JSON.stringify([opts.label, prompt, opts.schema])
  const base = crypto.createHash('sha256').update(asked).digest('hex').slice(0, 10)
  seen[base] = (seen[base] || 0) + 1
  const key = seen[base] > 1 ? `${base}-${seen[base]}` : base
  const label = opts.label || key
  journal.push({ type: 'started', agentId: key, label })
  const answer = path.join(dir, 'answers', key + '.json')
  if (fs.existsSync(answer)) {
    let value, why = ''
    const raw = fs.readFileSync(answer, 'utf8')
    if (raw.trim() === 'null') return Promise.resolve(null)  // a task given up: the workflow's own failed agent
    try { value = opts.schema ? JSON.parse(raw) : plain(raw) } catch (e) { why = e.message }
    if (!why && opts.schema) why = fault(value, opts.schema)
    if (!why) {
      journal.push({ type: 'result', agentId: key, result: value })
      return Promise.resolve(value)
    }
    bad.push(`${label}: ${why}`)
    fs.renameSync(answer, answer + '.bad')
  }
  const r = role(opts.agentType)
  const chosen = [opts.model || r.model, opts.effort && `${opts.effort} effort`].filter(Boolean).join(', ')
  const model = chosen ? `; the plugin's model for it: ${chosen}` : ''
  const how = opts.schema
    ? `Write one JSON value, nothing else, to ${answer} with the Write tool. It must follow this JSON schema:\n\n` +
      JSON.stringify(opts.schema)
    : `Write what the task asks you to return, as one JSON string, to ${answer} with the Write tool.`
  fs.writeFileSync(path.join(dir, 'tasks', key + '.md'), [`# ${label} (role: ${r.name}${model})`, '', r.body, '',
    '## Your task', '', prompt, '', '## Your answer', '', how, ''].join('\n'))
  waiting.push(`${key}\t${r.name}\t${label}`)
  return new Promise(() => {})
}
const failed = e => {
  logs.push(`failed: ${e.message}`)
  return null
}
const parallel = thunks => Promise.all(thunks.map(t => Promise.resolve().then(t).catch(failed)))
const pipeline = (list, ...stages) => Promise.all(list.map(async (item, i) => {
  let v = item
  try {
    for (const s of stages) {
      v = await s(v, item, i)
      if (v === null) return null
    }
  } catch (e) { return failed(e) }
  return v
}))
const text = fs.readFileSync(run, 'utf8').replace(/^export const meta/m, 'const meta')
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor
const body = new AsyncFunction('agent', 'parallel', 'pipeline', 'phase', 'log', 'args', 'budget', text)
let result, ended = false
const budget = { total: null, spent: () => 0, remaining: () => Infinity }
body(agent, parallel, pipeline, () => {}, m => logs.push(String(m)), undefined, budget)
  .then(v => { result = v; ended = true }, e => { console.error(`the workflow stopped: ${e.stack}`); process.exit(1) })
process.on('beforeExit', () => {
  for (const l of logs) console.log('log: ' + l)
  for (const b of bad) console.log('answer refused, asked again: ' + b)
  if (ended && !waiting.length) {
    fs.writeFileSync(path.join(dir, 'result.json'), JSON.stringify(result, null, 1))
    fs.writeFileSync(path.join(dir, 'journal.jsonl'), journal.map(j => JSON.stringify(j)).join('\n') + '\n')
    const answers = journal.filter(j => j.type === 'result').length
    console.log(`done: ${answers} answers; result.json and journal.jsonl in ${dir}`)
    process.exit(0)
  }
  console.log(`${waiting.length} task(s) wait in ${path.join(dir, 'tasks')}:`)
  for (const w of waiting) console.log(w)
  process.exit(3)
})
