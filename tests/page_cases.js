// The two pages on made-up data: each page's own script, in a small document that has what it uses.
// usage: node page_cases.js <templates folder> <case>
// Exit 0: the case holds; else its first difference on stderr, exit 1. The clock is fixed: Tue 1 Dec 2026, 12:00.
const A = require('assert')
const fs = require('fs')
const vm = require('vm')
const [, , TEMPLATES, CASE] = process.argv
const read = (file) => fs.readFileSync(TEMPLATES + '/' + file, 'utf8')
const withTools = (page) => read(page + '/index.html').replace('{{TEXT_TOOLS}}', () => read('texts/texts.js'))
const [PAGE, QUESTIONS] = ['dashboard', 'questions'].map(withTools)
// A page's texts as page_texts.py puts them in; LANGUAGE is the one the next page is opened in.
let LANGUAGE = 'en'
const textsOf = (page) => {
  const { locale, ...of } = JSON.parse(read(`texts/${LANGUAGE === 'marked' ? 'en' : LANGUAGE}.json`))
  return LANGUAGE === 'marked' ? { ...marked(of[page]), locale: 'zh' } : { ...of[page], locale }
}
// The English texts in marks, and days and numbers of a language with other letters: a small Latin letter outside the
// marks is a text that no file holds.
const marked = (text) =>
  typeof text === 'string'
    ? `«${text.replace('{link}', '»{link}«')}»` // a link of the page's own stands there
    : Object.fromEntries(Object.entries(text).map(([key, form]) => [key, marked(form)]))
const unmarked = (text) => {
  const less = text.replace(/«[^«»]*»/g, '')
  return less === text ? /[a-z]{2,}/.test(text) : unmarked(less)
}

// Intl writes some spaces narrow, by its version.
const wide = (text) => text.replace(/[\u2009\u202f]/g, ' ')

class El {
  constructor(tag) {
    Object.assign(this, {
      tagName: tag.toUpperCase(),
      childNodes: [],
      attrs: {},
      className: '',
      style: {},
      on: {},
      hidden: false,
      open: false,
      value: '',
      dataset: {},
      offsetTop: 0,
      offsetHeight: 0,
      offsetLeft: 0
    })
  }
  get children() {
    return this.childNodes.filter((n) => typeof n === 'object')
  }
  get firstChild() {
    return this.childNodes[0] || null
  }
  get lastChild() {
    return this.childNodes[this.childNodes.length - 1] || null
  }
  get textContent() {
    return wide(this.childNodes.map((n) => (typeof n === 'string' ? n : n.textContent)).join(''))
  }
  set textContent(v) {
    this.childNodes = String(v) ? [String(v)] : []
  }
  append(...kids) {
    this.childNodes.push(...kids.map((k) => (typeof k === 'object' ? k : String(k))))
  }
  replaceChildren(...kids) {
    this.childNodes = []
    this.append(...kids)
  }
  setAttribute(k, v) {
    this.attrs[k] = String(v)
  }
  getAttribute(k) {
    return k in this.attrs ? wide(this.attrs[k]) : null
  }
  addEventListener(type, fn) {
    ;(this.on[type] = this.on[type] || []).push(fn)
  }
  fire(type, event) {
    ;(this.on[type] || []).forEach((f) => f(event))
  }
  focus() {
    El.focused = this
  }
  scrollIntoView() {
    El.scrolled = this.id
  }
  all(tag) {
    return this.inside().filter((n) => n.tagName === tag.toUpperCase())
  }
  inside() {
    return this.children.flatMap((c) => [c, ...c.inside()])
  }
  querySelector(tag) {
    return this.all(tag)[0] || null
  }
  // What a reader sees: one text a line, an unfolding row's body only when it is open.
  lines() {
    const own = this.childNodes.some((n) => typeof n === 'string')
    if (this.hidden) return []
    if (own || !this.childNodes.length) return this.textContent.trim() ? [this.textContent.trim()] : []
    return this.children
      .filter((c, i) => this.tagName !== 'DETAILS' || this.open || i === 0)
      .flatMap((c) => c.lines())
  }
}

// Runs a page with this data: {drawn, parts, box}, its elements by data-draw and by id, and its window. more: what
// else its window has.
const open = (html, data, more = {}) => {
  const [drawn, parts, faults] = [{}, {}, []]
  const body = html.slice(html.indexOf('<body>'), html.lastIndexOf('<script type'))
  for (const [, tag, said] of body.matchAll(/<(\w+)((?:\s+[\w-]+(?:="[^"]*")?)*)\s*>/g)) {
    const attrs = Object.fromEntries([...said.matchAll(/([\w-]+)(?:="([^"]*)")?/g)].map((m) => [m[1], m[2] || '']))
    const n = Object.assign(new El(tag), { hidden: 'hidden' in attrs, id: attrs.id })
    if (attrs.id) parts[attrs.id] = n
    if (attrs['data-draw']) drawn[attrs['data-draw']] = n
  }
  const blocks = { 'ja-data': data, 'ja-texts': textsOf(html === PAGE ? 'dashboard' : 'questions') }
  const all = () => Object.values(parts).flatMap((p) => [p, ...p.inside()])
  const box = {
    document: {
      createElement: (t) => new El(t),
      createElementNS: (ns, t) => new El(t),
      getElementById: (id) =>
        id in blocks ? { textContent: JSON.stringify(blocks[id]) } : all().find((n) => n.id === id) || null,
      querySelector: (sel) => drawn[sel.match(/^\[data-draw="([^"]+)"\]$/)[1]],
      querySelectorAll: (sel) => all().filter((n) => '.' + n.className === sel),
      addEventListener() {},
      activeElement: { id: '' }
    },
    scrollY: 0,
    scrollTo() {},
    addEventListener() {},
    console: { error: (name, e) => faults.push(name + ': ' + (e.stack || e)), warn() {} },
    ...more
  }
  box.window = box
  vm.createContext(box)
  vm.runInContext(
    `{ const Real = Date; const NOW = new Real(2026, 11, 1, 12).getTime()
    globalThis.Date = class extends Real { 
      constructor (...a) { if (a.length) super(...a); else super(NOW) }
      static now () { return NOW }
    } }`,
    box
  )
  vm.runInContext(html.slice(html.lastIndexOf('<script>') + 8, html.lastIndexOf('</script>')), box)
  A.deepEqual(faults, [])
  return { drawn, parts, box }
}

// The dashboard with this data: at(name) is what a drawing fills, part(id) an element by its id, shown() the tabs'
// parts on the page, tab(id) presses one, search(id, text) types, value(code) reads the page's own names.
const show = (data, hash = '') => {
  const links = []
  const history = { replaceState: (a, b, url) => links.push(url) }
  const { drawn, parts, box } = open(PAGE, data, { location: { hash }, history })
  return {
    at: (n) => drawn[n],
    all: { ...drawn, ...parts },
    part: (id) => parts[id],
    links,
    value: (code) => vm.runInContext(code, box),
    lines: (n) => drawn[n].lines(),
    shown: () => ['overview', 'for-you', 'applications', 'more'].filter((id) => !parts[id].hidden),
    tab: (id) => parts['tab-' + id].fire('click'),
    rows: (n) => drawn[n].children.map((c) => c.lines()),
    search: (id, value) => {
      Object.assign(parts[id], { value }).fire('input', { target: parts[id] })
    },
    press: (n, i = 0) => drawn[n].all('button')[i].fire('click')
  }
}
const RUN = { state: '', days: 'weekdays', time: '19:00' }
const META = { generated: '2026-12-01 11:25', mail: '', run: RUN, unfinished: false, questions: '' }
const EMPTY = { problems: [], actions: [], applications: [], steps: [], logins: [], excluded: [], events: [] }
const page = ({ meta, ...data }, hash) => show({ ...EMPTY, ...data, meta: { ...META, ...meta } }, hash)
const app = (id, company, role, stage, applied = '2026-11-20', more = {}) => ({
  id,
  company,
  role,
  stage,
  applied,
  where: '',
  mode: '',
  status: '',
  cv: '',
  folder: '',
  warn: [],
  again: '',
  ended: false,
  ...more
})
const step = (key, name, state, more = {}) => ({
  key,
  app: key.split('#')[0],
  step: name,
  state,
  date: '',
  due: '',
  done: '',
  detail: '',
  also: [],
  ...more
})
const login = (id, name, kind, status, more = {}) => ({
  ...{ id, name, kind, status, checked: '2026-12-01 08:00', note: '', fix: '', link: '', jobs: 0 },
  ...{ needs: false, stale: false, ...more }
})

// The Questions page with these questions and the saved answers: card(id) are its lines in the list of its kind or
// under Done, press(id, word) presses its button, told what Claude was told.
const ask = async (questions, saved = {}, { signedIn = true, sending = 'available' } = {}) => {
  const [answers, told] = [{ ...saved }, []]
  let changed = () => {}
  const doc = (id) => ({
    set: async (answer) => changed((answers[id] = answer)),
    delete: async () => changed(delete answers[id])
  })
  const answered = () => ({ docs: Object.entries(answers).map(([id, data]) => ({ id, data: () => data })) })
  const store = {
    doc,
    onSnapshot: (hear) => {
      changed = () => hear(answered())
      changed()
    }
  }
  const comments = {
    canSendToClaude: async () => sending,
    anchorFor: async () => 'here',
    sendToClaude: async ({ text }) => told.push(text)
  }
  const claude = { use: async (name) => (signedIn ? { db: { collection: () => store }, comments }[name] : null) }
  const rows = questions.map((q) => ({ jobs: [], ...q }))
  const status = { at: '2026-11-30T10:00:00Z', summary: [{ code: 'handled.recorded', values: { n: 1 } }], open: rows.length, dashboard: '' }
  const { parts, box } = open(QUESTIONS, { questions: rows, status }, { claude })
  const settle = () => new Promise((done) => setTimeout(done, 5))
  await settle()
  const lists = ['task', 'decision', 'fact', 'job', 'general', 'done'].map((kind) => parts['list-' + kind])
  const cardOf = (text) =>
    lists.flatMap((l) => l.children).find((c) => c.className.startsWith('card') && c.lines().join('\n').includes(text))
  return {
    parts,
    answers,
    told,
    card: (text) => cardOf(text).lines(),
    typed: (text) => cardOf(text).inside().find((n) => n.className === 'typed'),
    find: (id) => box.document.getElementById(id),
    press: async (text, word) => {
      const place = text ? cardOf(text) : parts.sendbar
      const button = text ? place.all('button').find((b) => b.textContent === word) : parts.send
      button.fire('click')
      await settle()
    }
  }
}

const CASES = {
  // The Questions page: each question with its buttons or its box; an answer is saved, changed, cleared, sent.
  async answers() {
    const p = await ask([
      { id: 't', kind: 'task', text: 'Sign in to Acme', task: 'sign-in', link: 'https://acme.example.com', urgent: true, ends: '2026-12-01T20:00' },
      { id: 'd', kind: 'decision', text: 'Allow Globex?', employer: 'Globex', category: 'Defence', detail: 'radars', earlier: { answer: 'allow', date: '2026-11-20' } },
      { id: 'f', kind: 'fact', text: 'Any allergy?', personal: true, jobs: ['Acme · Dev'] },
      { id: 'j', kind: 'job', text: 'Apply still?', options: [{ value: 'apply', label: 'Apply' }, { value: 'skip', label: 'Skip it' }] },
      { id: 'o', kind: 'general', text: 'Old one', done: true, note: 'Claude did it.', noted_at: '2026-11-30T09:00:00Z' }
    ])
    A.equal(p.parts.tally.textContent, '1 to do · 3 open questions · 0 answered · 1 done')
    A.deepEqual(p.card('Sign in'), ['Sign in to Acme: posting ends today 20:00', 'Open the sign-in page', 'urgent', 'Done'])
    A.equal(p.parts['dash-link'].textContent, 'All your applications, logins and interviews: your dashboard.')
    A.match(p.parts.handled.textContent, /^Last handled by Claude: 30 Nov, \d\d:00 · 1 recorded$/)
    A.deepEqual(p.card('Allow Globex?'), ['Globex', 'Allow Globex?', 'answered before: allow, Fri 20 Nov', 'radars', 'Allow', 'Discuss', 'Exclude'])
    A.deepEqual(p.card('Any allergy?').slice(0, 3), ['Any allergy?', 'Acme · Dev', 'private'])
    A.deepEqual(p.card('Apply still?').slice(1), ['Apply', 'Discuss', 'Skip it'])
    A.match(p.card('Old one').join(), /^Old one,Done, .*Claude did it\.$/)
    A.deepEqual([p.parts['sec-general'].hidden, p.parts['sec-done'].hidden, p.parts.send.disabled], [true, false, true])

    p.typed('Any allergy?').value = 'pea' // typed and not saved
    await p.press('Allow Globex?', 'Allow')
    A.equal(p.answers.d.answer, 'allow')
    A.match(p.card('Allow Globex?').pop(), /^Saved: Allow\. Press it again to clear\.$/)
    A.equal(p.typed('Any allergy?').value, 'pea', 'another card never loses its text')
    await p.press('Allow Globex?', 'Allow')
    A.equal(p.answers.d, undefined)
    await p.press('Allow Globex?', 'Exclude')
    await p.press('Any allergy?', 'Save')
    A.equal(p.parts.send.textContent, 'Send my 2 answers to Claude')
    await p.press('')
    A.equal(p.told.length, 1)
    A.match(p.told[0], /2 new: 0 done, 1 employer, 1 about me, 0 for one job, 0 other/)
    A.ok(!p.told[0].includes('pea'), 'no answer leaves the store')
    A.match(p.card('Allow Globex?').join(), /Sent to Claude, .*Exclude$/)
    A.equal(p.parts.tally.textContent, '1 to do · 1 open question · 0 answered · 3 done')

    const ends = await ask([
      { id: 'a', kind: 'task', text: 'Ended', task: 'sign-in', ends: '2026-11-30' }, // a day alone ends at its end
      { id: 'b', kind: 'task', text: 'Soon', task: 'sign-up', ends: '2026-12-01' },
      { id: 'c', kind: 'task', text: 'Later', task: 'sign-up', ends: '2026-12-07T20:00' }
    ])
    A.deepEqual(
      ['Ended', 'Soon', 'Later'].map((text) => ends.card(text)[0]),
      ['Ended: posting ended Mon 30 Nov', 'Soon: posting ends today', 'Later: posting ends Mon 7 Dec 20:00']
    )

    await p.press('Apply still?', 'Discuss')
    A.deepEqual([p.told[1], p.answers.j.answer], ['Questions page: please discuss question j.', 'discuss'])
    A.ok(p.answers.j.sent)
  },
  // A reader who is not signed in can answer nothing; with no Claude session the answers wait for the run.
  async nobody() {
    const one = [{ id: 'f', kind: 'fact', text: 'Notice?', personal: true }]
    const out = await ask(one, {}, { signedIn: false })
    A.equal(out.parts.notice.hidden, false)
    await out.press('Notice?', 'Save')
    A.deepEqual(out.answers, {})
    const late = await ask(one, { f: { answer: 'weeks', at: '2026-12-01T08:00:00Z' } }, { sending: 'no_session' })
    A.equal(late.parts.send.disabled, true)
    A.match(late.parts['send-hint'].textContent, /^No Claude session is listening/)
    A.equal(late.parts.empty.hidden, true)
    A.equal((await ask([])).parts.empty.hidden, false)
  },

  // The last run, under More: its problems by step, each fix after its problem; a run cut short said at the top too.
  problems() {
    const FIX = 'searches.py query 146 "<the other titles>"'
    const p = page({
      meta: {
        run: { ...RUN, state: 'ok', began: '2026-11-30 22:00', ended: '2026-11-30 22:34' },
        mail: '2026-11-30 22:04'
      },
      problems: [
        { step: 'search', what: 'a search found nothing: 146 Java Engineer, Rome', do: FIX },
        { step: 'apply', what: "Acme's form asked for a phone number", do: '' },
        { step: 'search', what: 'Indeed held the search: 429', do: 'run it again tomorrow' }
      ]
    })
    A.deepEqual(p.lines('s-run'), ['Last run', '3 problems', '3'])
    A.deepEqual(p.lines('run-rows'), [
      'Last run Mon 30 Nov 22:00 to 22:34: finished, 3 problems. Next: weekdays at 19:00.',
      'Search: 2',
      'a search found nothing: 146 Java Engineer, Rome ' + FIX,
      'Indeed held the search: 429 run it again tomorrow',
      'Apply: 1',
      "Acme's form asked for a phone number"
    ])
    A.deepEqual(p.lines('h-when'), ['Updated 11:25 · mail checked Mon 30 Nov 22:04'])
    const cut = page({ meta: { unfinished: true, generated: '2026-11-30 11:25' } })
    A.deepEqual(cut.lines('s-run'), ['Last run', 'did not finish'])
    A.deepEqual(cut.lines('h-when'), ['Updated Mon 30 Nov 11:25 · mail not checked yet · the last run did not finish'])
    A.deepEqual(page({}).lines('s-run'), ['Last run', 'No problems'])
    const run = (more) => page({ meta: { run: { ...RUN, ...more } } }).lines('run-rows')[0]
    A.equal(run({ days: 'none' }), 'No run recorded yet. No run scheduled.')
    A.equal(
      run({ state: 'running', began: '2026-12-01 11:00', days: 'mon,wed' }),
      'Last run started 11:00: still running when this page was made. Next: Mon, Wed at 19:00.'
    )
    A.equal(
      run({ state: 'failed', ended: '2026-12-01 09:10', days: 'daily' }),
      'Last run ended 09:10: failed. Next: every day at 19:00.'
    )
  },
  // The filters: each status with its count, zero ones left out; Open is what was sent and is undecided.
  filters() {
    const stages = ['approved', 'held', 'pending', 'no-answer', 'not-sent', 'rejected', 'closed', 'declined']
    const apps = stages.flatMap((s, i) =>
      Array.from({ length: i + 1 }, (_, n) => app(`${i}-${n}`, `Acme ${i}`, `Role ${n}`, s))
    )
    const p = page({ applications: apps })
    A.deepEqual(p.lines('app-filters'), [
      'Open 10',
      'All 36',
      'Moving forward 1',
      'Waiting after a step 2',
      'Waiting for a reply 3',
      'No answer 4',
      'Not sent 5',
      'Rejected 6',
      'Closed 7',
      'Declined 8'
    ])
    const chips = p.at('app-filters').children
    const pressed = () => chips.filter((c) => c.getAttribute('aria-pressed') === 'true').map((c) => c.textContent)
    A.deepEqual([pressed(), p.rows('app-rows').length], [['Open 10'], 10])
    stages.forEach((s, i) => {
      chips[i + 2].fire('click')
      A.deepEqual([pressed(), p.rows('app-rows').length], [[chips[i + 2].textContent], i + 1])
      const marks = p
        .at('app-rows')
        .children[0].all('span')
        .filter((x) => x.className.startsWith('ja-pill '))
      A.deepEqual(
        marks.map((m) => [m.textContent, m.all('svg').length]),
        [[chips[i + 2].textContent.replace(/ \d+$/, ''), 1]],
        'the status is a word and a sign'
      )
    })
    A.deepEqual(page({ applications: [app('J1', 'Acme', 'Dev', 'rejected')] }).lines('app-filters'), [
      'Open 0',
      'All 1',
      'Rejected 1'
    ])
  },
  // For you: the person's rows alone, the questions first; Claude's own and the sign-ins nothing waits on under More.
  needs() {
    const apps = [app('A1', 'Acme', 'Engineer', 'pending'), app('A2', 'Acme', 'Lead', 'pending')]
    const PAGE_OF = 'https://claude.ai/artifact/q'
    const own = [
      { key: 'q', app: '', apps: ['A1', 'A2'], kind: 'queued', due: '', text: '2 applications prepared, to send' },
      { key: 'w', app: 'A2', kind: 'working', due: '', text: 'filling the form' },
      { key: 't', app: 'A1', kind: 'task', due: '2026-12-09', text: 'online test', link: 'https://example.com/t' },
      { key: 'l', app: 'A2', kind: 'todo', due: '2026-11-21', text: 'reply to the recruiter', link: 'javascript:x' },
      { key: 'i', app: 'A1', kind: 'info', due: '', text: 'Do you hold a licence?', link: PAGE_OF }
    ]
    const p = page({ applications: apps, actions: own, meta: { questions: PAGE_OF } })
    A.deepEqual(p.lines('y-questions'), [
      '1 question for you',
      'Do you hold a licence?',
      'Acme – Engineer',
      'Answer on the Questions page'
    ])
    A.deepEqual(p.lines('y-tasks'), [
      '2 tasks for you',
      'Task',
      'online test',
      'Acme – Engineer · due Wed 9 Dec (in 8 days)',
      'Open the task',
      'Past due',
      'reply to the recruiter',
      'Acme – Lead · was due Sat 21 Nov (10 days ago)'
    ])
    const links = (n) =>
      p
        .at(n)
        .all('a')
        .map((a) => a.href)
    A.deepEqual([links('y-questions'), links('y-tasks')], [[PAGE_OF], ['https://example.com/t']], 'web links only')
    A.deepEqual([p.lines('n-you'), p.lines('o-now').slice(-3)], [['3'], ['1', 'Question for you', '+ 2 tasks']])
    A.deepEqual(p.lines('s-claude').slice(-1), ['2'])
    A.deepEqual(p.lines('claude-rows'), [
      'In progress 1',
      'filling the form',
      'Acme – Lead',
      'Queued 1',
      '2 applications prepared, to send',
      'Acme – Engineer; Acme – Lead'
    ])
    const site = (n, jobs) => login('S' + n, 'Site ' + n, 'site', 'expired', { needs: true, jobs })
    const many = page({
      applications: apps,
      logins: [site(1, 0), site(2, 2), site(3, 0), login('G', 'Mail', 'connector', 'needs-reconnect', { needs: true })],
      actions: [
        { key: 'login:S2', login: 'S2', kind: 'click', text: 'Sign in again to Site 2' },
        { key: 'login:G', login: 'G', kind: 'click', text: 'Reconnect Mail' }
      ]
    })
    A.deepEqual(many.lines('y-tasks'), ['2 tasks for you', 'Sign in', 'Sign in again to Site 2', 'Sign in', 'Reconnect Mail'])
    A.deepEqual(many.lines('s-logins'), ['Logins', '2 need you. 2 sites signed out; nothing waits on them', '4'])
    A.deepEqual(
      many.lines('login-rows').filter((x) => / \d$/.test(x) && !/^Site/.test(x)),
      ['Needs you 2', 'Signed out, nothing waits on them 2']
    )
    const none = page({ actions: [own[1]], applications: apps })
    A.deepEqual(
      [none.lines('n-you'), none.lines('y-questions')[0], none.lines('y-tasks'), none.lines('o-now').slice(-2)],
      [[], 'Nothing waits on you', [], ['0', 'Questions for you']]
    )
  },
  // A thing to do changes with the reader's day: late past its day, urgent when due by tomorrow; a sign-in goes by the
  // end of its posting.
  due() {
    const to = (kind, text, more) => ({ key: text, app: 'A1', kind, text, ...more })
    const p = page({
      applications: [app('A1', 'Acme', 'Dev', 'not-sent', '')],
      actions: [
        to('todo', 'far', { due: '2026-12-20', where: 'pc' }),
        to('task', 'yesterday', { due: '2026-11-30' }),
        to('todo', 'tomorrow', { due: '2026-12-02', where: 'phone' }),
        to('click', 'ends in a week', { ends: '2026-12-08T12:00:00' }),
        to('click', 'ends tonight', { ends: '2026-12-01T20:00:00' }),
        to('click', 'ended', { ends: '2026-12-01T09:00:00' })
      ]
    })
    A.deepEqual(
      p.at('y-tasks').children[1].children.map((c) => c.lines().slice(0, 2)),
      [
        ['Urgent', 'tomorrow'],
        ['Click', 'ends in a week'],
        ['Urgent', 'ends tonight'],
        ['Task', 'far'],
        ['Past due', 'yesterday'],
        ['Past due', 'ended']
      ]
    )
    A.match(p.lines('y-tasks').join('\n'), /from your phone · due Wed 2 Dec \(tomorrow\)/)
    A.match(p.lines('y-tasks').join('\n'), /posting ends Tue 1 Dec 20:00/)
  },
  // Overview's Next up: the nearest first, a calendar event on its job's step; a row in Applications says what is next
  // or what is awaited, since when.
  active() {
    const event = (id, day, title, more = {}) => ({
      ...{ id, title, start: day + 'T10:00:00', end: day + 'T10:30:00', where: '', link: '', job: '' },
      ...more
    })
    const p = page({
      applications: [
        app('A1', 'Acme', 'Engineer', 'approved'),
        app('A2', 'Acme', 'Lead', 'approved'),
        app('B1', 'Beta', 'Dev', 'approved'),
        app('C1', 'Gamma', 'Dev', 'held'),
        app('D1', 'Delta', 'Dev', 'pending'),
        app('E1', 'Eps', 'Dev', 'rejected', '2026-11-01', { ended: true }),
        app('F1', 'Zeta', 'Dev', 'approved')
      ],
      steps: [
        step('A1#1', 'Screen', 'done', {
          date: '2026-11-26',
          done: '2026-11-26',
          time: '09:00-09:20',
          detail: 'Jane Doe',
          also: ['A2']
        }),
        step('A1#2', 'Call', 'upcoming', { date: '2026-12-04', also: ['A2'] }),
        step('B1#1', 'Talk', 'proposed'),
        step('C1#1', 'Test', 'done', {
          date: '2026-11-20',
          done: '2026-11-20',
          awaits: 'Gamma: feedback',
          since: '2026-11-22'
        }),
        step('F1#1', 'Intro', 'past', { date: '2026-11-30' })
      ],
      events: [
        event('e1', '2026-12-04', 'Acme', { job: 'A1', call: true, link: 'https://meet.example.com/a' }),
        event('e2', '2026-12-02', 'Job fair', { where: 'Main street' }),
        event('e3', '2026-12-08', 'Delta', { job: 'D1' }),
        event('e4', '2026-12-03', 'Eps', { job: 'E1' }),
        event('e5', '2026-11-30', 'Over'),
        event('e6', '', 'Reply due', { start: '2026-12-09', end: '2026-12-10' })
      ]
    })
    const nexts = p.at('o-next').children[1].children.map((c) => c.lines())
    A.deepEqual(p.at('o-next').children[0].lines(), ['Next up', 'tomorrow'])
    A.deepEqual(nexts, [
      ['2 Dec', 'Job fair', 'Wed 2 Dec · 10:00–10:30 · Main street'],
      ['4 Dec', 'Acme', 'Call', 'Fri 4 Dec · 10:00–10:30 · Video call', 'Join the call', 'See the process'],
      ['8 Dec', 'Delta', 'Delta', 'Tue 8 Dec · 10:00–10:30', 'See the process'],
      ['9 Dec', 'Reply due', 'Wed 9 Dec'],
      ['No day yet', 'Beta', 'Talk', 'Proposed', 'See the process']
    ])
    A.equal(
      p.at('o-next').lastChild.textContent,
      'Zeta · Intro, Mon 30 Nov. Not marked yet: tell Claude how it went.'
    )
    p.at('o-next').all('button')[0].fire('click')
    A.deepEqual([p.shown(), p.lines('app-only'), p.rows('app-rows').length], [['applications'], ['Acme'], 2])
    p.at('o-next').all('button')[2].fire('click')
    A.deepEqual(
      p.lines('app-rows').slice(0, 5),
      ['Beta', 'sent Fri 20 Nov', 'Dev', 'Next: Talk, no day yet', 'Moving forward'],
      'one row: open at once'
    )
    A.ok(p.at('app-rows').all('details')[0].open)
    p.at('o-now').children[1].fire('click')
    A.deepEqual(
      p.rows('app-rows').map((r) => r.slice(3)),
      [
        ['feedback', 'Since Sun 22 Nov (9 days ago)', 'Waiting after a step'],
        ['Next: Delta, Tue 8 Dec 10:00, in 7 days', 'Waiting for a reply']
      ]
    )
    A.deepEqual([p.lines('s-steps'), p.at('step-rows').all('li').length], [
      ['All hiring steps', '2 ahead, 1 waiting on an employer, 2 behind', '5'],
      5
    ])
    A.deepEqual(page({}).lines('o-next'), ['Next up', 'No step or event ahead.'])
  },
  // Overview's numbers: the parts add up to the whole, a percent too, and each opens exactly its applications.
  overview() {
    const of = (n, stage, day) => Array.from({ length: n }, (_, i) => app(stage + day + i, 'Acme', 'Dev', stage, day))
    const apps = [
      of(1, 'approved', '2026-11-25'),
      of(1, 'held', '2026-12-01'),
      of(2, 'rejected', '2026-11-26'),
      of(1, 'closed', '2026-11-27'),
      of(3, 'pending', '2026-12-01'),
      of(2, 'declined', '2026-11-28'),
      of(4, 'no-answer', '2026-11-24'),
      of(5, 'rejected', '2026-10-01'),
      of(1, 'not-sent', '')
    ].flat()
    const p = page({ applications: apps })
    A.deepEqual(p.at('o-week').lines(), [
      'Last 7 days',
      '25 Nov – 1 Dec',
      '10',
      'applications sent',
      ...['20%', '30%', '30%', '20%'],
      ...['Positive', '2', '20%', 'Awaiting answer', '3', '30%'],
      ...['Negative', '3', '30%', 'Withdrawn by you', '2', '20%']
    ])
    A.deepEqual(p.lines('o-now'), [
      ...['1', 'In progress', '4', 'Awaiting reply', '+ 4 silent over 2 weeks', '0', 'Questions for you']
    ])
    A.deepEqual(p.lines('o-all').slice(1, 3), ['19', 'sent in all'])
    A.deepEqual(p.lines('o-all').slice(-2), [
      'Reply rate 53%',
      'An answer came to 10 of the 19 sent: positive, or negative (rejected, or the position closed).'
    ])
    const count = () => p.rows('app-rows').length
    const open = (box, i) => p.at(box).all('button')[i].fire('click')
    // The number, the four parts of the bar, the four rows of the legend.
    for (const [box, counts] of [
      ['o-week', [10, 2, 3, 3, 2, 2, 3, 3, 2]],
      ['o-all', [19, 2, 7, 8, 2, 2, 7, 8, 2]]
    ]) {
      counts.forEach((n, i) => {
        p.tab('overview')
        open(box, i)
        A.deepEqual([p.shown(), count()], [['applications'], n], `${box} ${i}`)
      })
    }
    A.deepEqual(p.lines('app-only'), ['Withdrawn by you, all time'])
    p.press('app-only')
    A.deepEqual([p.lines('app-only'), count()], [[], 20], 'its chip takes the list off')
    const cols = p.at('o-weeks').children[1].children
    A.deepEqual(
      cols.map((c) => c.lines()[0]),
      ['0', '0', '0', '0', '0', '0', '4', '10']
    )
    A.deepEqual(
      cols[7].all('i').map((i) => i.style.height),
      ['24px', '36px', '36px', '24px']
    )
    A.equal(cols[6].getAttribute('aria-label'), '18 – 24 Nov: 4 sent, 4 awaiting')
    const week = () => p.at('o-weeks').children[2].lines()
    A.deepEqual(week().slice(0, 2), ['25 Nov – 1 Dec', '10 sent'])
    A.deepEqual(week().slice(2), ['2 positive', '3 awaiting', '3 negative', '2 withdrawn', 'Open these 10'])
    p.tab('overview')
    cols[6].fire('click')
    A.deepEqual([p.shown(), week().slice(0, 2)], [['overview'], ['18 – 24 Nov', '4 sent']], 'a first tap: its numbers')
    cols[6].fire('click')
    A.deepEqual([p.shown(), count(), p.lines('app-only')], [['applications'], 4, ['Sent 18 – 24 Nov']], 'then its list')
    cols[5].fire('pointerenter', { pointerType: 'touch' })
    A.equal(week()[0], '18 – 24 Nov', 'a finger does not hover')
    cols[5].fire('pointerenter', { pointerType: 'mouse' })
    A.deepEqual(week(), ['11 – 17 Nov', '0 sent', '0 positive', '0 awaiting', '0 negative'])

    const shares = p.value('shares')
    A.deepEqual(
      [[1, 1, 1], [1, 199], [0, 0], [5, 0], [1, 1, 297, 1]].map((ns) => [...shares(ns)].join(' ')),
      ['34% 33% 33%', '<1% 99%', '0% 0%', '100% 0%', '<1% <1% 99% <1%']
    )
    const quiet = page({ applications: of(1, 'closed', '2026-11-10') })
    A.deepEqual(quiet.lines('o-week').slice(2), [
      '0',
      'applications sent',
      'The last one was sent 3 weeks ago, Tue 10 Nov.'
    ])
    A.equal(quiet.at('o-week').all('button').length, 0, 'nothing to open')
    const none = page({})
    A.deepEqual(none.lines('o-week').slice(-1), ['None sent yet.'])
    A.deepEqual(none.lines('o-all'), ['All applications', '0', 'sent in all'])
      },
  // Applications: newest first, 30 at a time; a search counts every status; a tap has the rest of the record.
  applications() {
    const day = (n) => '2026-11-' + String(n + 1).padStart(2, '0')
    const apps = Array.from({ length: 64 }, (_, n) =>
      app('J' + n, 'Acme ' + n, 'Dev', 'pending', day(n % 30))
    ).concat([
      app('R1', 'Şirket', 'Lead', 'rejected', '2026-11-02', {
        where: 'Rome',
        mode: 'hybrid',
        cv: 'Java',
        status: { code: 'status.rejected', values: { day: { day: '2026-11-09' } } },
        folder: 'rejected/x',
        warn: [{ code: 'warning', values: { label: 'Gambling', level: { code: 'level.indirect' }, fact: 'a stake' } }],
        again: 'J3',
        ended: true
      })
    ])
    const p = page({ applications: apps, steps: [step('R1#1', 'Phone', 'ended', { date: '2026-11-05' })] })
    const n = () => p.rows('app-rows').length
    A.deepEqual(
      [n(), p.lines('app-count'), p.rows('app-rows')[0].slice(1, 3)],
      [30, ['64 applications, newest first, 30 shown'], ['sent Mon 30 Nov', 'Dev']]
    )
    p.press('app-more')
    A.deepEqual([n(), El.focused.tagName, p.lines('app-more')], [60, 'SUMMARY', ['Show 4 more']])
    p.press('app-more')
    A.deepEqual([n(), p.lines('app-more'), new Set(p.rows('app-rows').map((r) => r[0])).size], [64, [], 64])
    p.search('app-search', ' sirket ')
    A.deepEqual(
      [p.lines('app-rows'), p.lines('app-filters')],
      [['Nothing here matches "sirket".'], ['Open 0', 'All 1', 'Waiting for a reply 0', 'Rejected 1']]
    )
    A.deepEqual(p.lines('app-more'), ['Show the 1 match in all applications'])
    p.press('app-more')
    const row = p.at('app-rows').children[0]
    row.children[0].open = true
    A.deepEqual(row.lines(), [
      'Şirket',
      'sent Mon 2 Nov',
      'Lead',
      'Rejected',
      'Warning',
      'Sent twice',
      'Status',
      'rejected on Mon 9 Nov',
      'Place',
      'Rome, hybrid',
      'CV',
      'Java',
      'Warning',
      'Gambling (indirect): a stake',
      'Sent twice',
      'The first was Dev, sent Wed 4 Nov',
      'Folder',
      'rejected/x',
      'Phone',
      'Thu 5 Nov · Ended'
    ])
    p.at('o-all').all('button')[0].fire('click')
    A.equal(p.value('STATE.q'), '', 'a list from Overview is never cut by an old search')
  },
  // The tabs: one shown, by tap, arrow key and address; an address of a part opens it. More: every login
  // and excluded employer is there.
  more() {
    const data = {
      logins: [
        login('a', 'Alpha', 'site', 'expired', { needs: true, jobs: 1, note: 'n', link: 'https://a.example.com/' }),
        login('b', 'Beta', 'connector', 'connected', { stale: true, checked: '2026-11-20 08:00' }),
        login('c', 'Gamma', 'site', 'odd')
      ],
      excluded: [
        {
          id: 'x',
          employer: 'Acme',
          withdrew: true,
          by: 'decision',
          why: [{ label: 'Defence industry', level: 'indirect' }],
          fact: 'sells parts',
          source: 'https://news.example.com/1',
          jobs: ['Dev'],
          since: '2026-11-10'
        },
        {
          id: 'y',
          employer: 'Globex',
          withdrew: false,
          by: 'rules',
          why: [{ label: 'Gambling', level: '' }],
          fact: 'runs a casino',
          source: '',
          jobs: [],
          since: ''
        }
      ]
    }
    const p = page(data)
    A.deepEqual(p.lines('login-rows'), [
      'Needs you 1',
      'Alpha',
      '1 application waits · checked 08:00',
      'n',
      'Signed out',
      'Connected 1',
      'Beta',
      'connector · not checked since Fri 20 Nov 08:00',
      'Connected',
      'Not signed in 1',
      'Gamma',
      'checked 08:00',
      'odd'
    ])
    A.deepEqual(p.rows('excl-rows'), [
      ['Acme', 'Defence industry (indirect) · you withdrew'],
      ['Globex', 'Gambling']
    ])
    p.search('excl-search', 'your rules')
    A.deepEqual([p.rows('excl-rows').length, p.lines('excl-count')], [1, ['1 of 2 employers']])
    A.deepEqual(p.shown(), ['overview'])
    const key = (id, k) => p.part('tab-' + id).fire('keydown', { key: k, preventDefault() {} })
    for (const [from, k, to] of [
      ['overview', 'ArrowRight', 'for-you'],
      ['for-you', 'End', 'more'],
      ['more', 'ArrowRight', 'overview'],
      ['overview', 'ArrowLeft', 'more'],
      ['more', 'Home', 'overview']
    ]) {
      key(from, k)
      A.deepEqual([p.shown(), El.focused.id, p.links.pop()], [[to], 'tab-' + to, '#' + to])
      const on = ['overview', 'for-you', 'applications', 'more'].map((t) => p.part('tab-' + t).getAttribute('tabindex'))
      A.deepEqual(on.filter((x) => x === '0').length, 1)
    }
    for (const [hash, tab, part] of [
      ['overview', 'overview'],
      ['for-you', 'for-you'],
      ['applications', 'applications'],
      ['more', 'more'],
      ['next-up', 'overview', 'next-up'],
      ['logins', 'more', 'logins'],
      ['excluded', 'more', 'excluded'],
      ['steps', 'more', 'steps'],
      ['no-such-part', 'overview']
    ]) {
      El.scrolled = undefined
      const q = page(data, '#' + hash)
      A.deepEqual([q.shown(), El.scrolled], [[tab], part], hash)
      if (tab === 'more' && part) A.ok(q.part(part).open, hash)
    }
    p.part('logins').open = true
    p.part('logins').fire('toggle')
    A.equal(p.links.pop(), '#logins')
  },
  // Another language is the texts' file alone: its words, its days, its plurals and its percents; the records' texts
  // stay as they are.
  async turkish() {
    LANGUAGE = 'tr'
    const p = page({
      applications: [
        app('A1', 'Acme', 'Engineer', 'approved', '2026-11-30', { mode: 'remote', where: 'Rome' }),
        app('A2', 'Beta', 'Dev', 'pending', '2026-11-28')
      ],
      steps: [step('A1#1', 'Tech call', 'upcoming', { date: '2026-12-12', time: '10:00' })],
      actions: [
        { key: 'q', app: '', apps: ['A1', 'A2'], kind: 'queued', text: { code: 'queued.send', values: { n: 2 } } },
        { key: 't', app: 'A1', kind: 'task', due: '2026-12-09', text: 'online test' }
      ]
    })
    A.deepEqual(p.lines('o-week').slice(0, 7), ['Son 7 gün', '25 Kas – 1 Ara', '2', 'başvuru gönderildi', '%50', '%50', 'Olumlu'])
    A.deepEqual(p.at('o-next').lines().slice(0, 5), ['Sırada', '11 gün sonra', '12 Ara', 'Acme', 'Tech call'])
    A.deepEqual(p.lines('y-tasks').slice(0, 4), [
      'Sana 1 görev',
      'Görev',
      'online test',
      'Acme – Engineer · son gün: 9 Ara Çar (8 gün sonra)'
    ])
    A.equal(p.lines('claude-rows')[1], '2 başvuru hazırlandı, gönderilecek')
    const q = await ask([{ id: 't', kind: 'task', text: 'Sign in to Acme', task: 'sign-in', link: 'https://acme.example.com' }])
    A.deepEqual(q.card('Sign in'), ['Sign in to Acme', 'Giriş sayfasını aç', 'Yaptım'])
    await q.press('Sign in', 'Yaptım')
    A.equal(q.answers.t.answer, 'done')
    A.equal(q.parts.send.textContent, "1 yanıtımı Claude'a gönder")
    await q.press('')
    A.match(q.told[0], /^Questions page: please record my answers \(1 new: 1 done/, 'what Claude reads stays English')
  },
  // A day written by hand that nothing can read stands as it is, and the page goes on.
  unreadable() {
    const p = page({
      applications: [app('A1', 'Acme', 'Dev', 'pending', '2026-11-20')],
      steps: [step('A1#1', 'Tech call', 'upcoming', { date: 'mid January' })]
    })
    A.match(p.lines('step-rows').join(' '), /mid January/)
  },
  // No page shows a word that is in no file: the records' texts are in capitals here, and the files' ones marked.
  async words() {
    LANGUAGE = 'marked'
    const said = (parts) =>
      Object.values(parts)
        .flatMap((p) => [p, ...p.inside()])
        .flatMap((n) => [n.getAttribute('aria-label'), n.title, n.placeholder, ...n.childNodes])
        .filter((text) => typeof text === 'string')
    const stages = ['approved', 'held', 'pending', 'no-answer', 'not-sent', 'rejected', 'closed', 'declined']
    const apps = stages.map((stage, i) =>
      app('A' + i, 'ACME ' + i, 'DEV', stage, i === 4 ? '' : '2026-11-2' + (i + 2), {
        ...{ mode: 'hybrid', where: 'ROME', cv: 'CV', folder: 'F', again: i ? 'A0' : '' },
        status: { code: 'status.' + stage, values: { why: 'X', n: 14, day: { day: '2026-11-09' } } }
      })
    )
    const more = [...Array(40)].map((_, i) => app('B' + i, 'BETA', 'DEV', 'pending', '2026-10-20'))
    const kinds = ['urgent', 'working', 'task', 'click', 'todo', 'info', 'queued']
    const data = {
      applications: [...apps, ...more],
      steps: [
        ...['done', 'cancelled', 'not-held', 'ended', 'proposed', 'upcoming', 'waiting'].flatMap((state, i) => [
          step(`A${i % 3}#${i}`, 'STEP', state, { date: i % 2 ? '2026-12-1' + i : '', done: '2026-11-30' }),
          step(`A1#1${i}`, 'STEP', state, { date: '2026-11-20', due: '2026-11-21', awaits: 'WORD', since: '2026-11-22' })
        ])
      ],
      actions: kinds.flatMap((kind, i) => [
        { key: 'k' + i, kind, app: 'A0', text: 'DO', due: '2026-12-09', where: 'pc', link: 'https://x.example.com' },
        { key: 'l' + i, kind, app: '', apps: apps.map((a) => a.id), text: 'DO', due: '2026-11-09', where: 'phone' },
        { key: 'm' + i, kind, app: 'A1', login: 'L1', text: 'DO', ends: '2026-12-0' + (i || 1) + 'T11:00' }
      ]),
      logins: ['expired', 'blocked', 'signed-in', 'connected', 'unknown', 'needs-sign-up'].map((status, i) =>
        login('L' + i, 'SITE', i % 2 ? 'connector' : 'site', status, { needs: i < 2, stale: i === 2, jobs: i })
      ),
      excluded: ['decision', 'rules', 'screening'].map((by, i) => ({
        ...{ employer: 'EVIL', group: !i, withdrew: !i, by, fact: i ? 'FACT' : '', source: '', since: '2026-11-10' },
        ...{ why: i ? [{ label: 'ARMS', level: 'indirect' }] : [], jobs: Array(7).fill('DEV') }
      })),
      problems: [{ step: 'setup check', what: 'WHAT', do: 'DO' }],
      events: [{ id: 'e', title: 'FAIR', start: '2026-12-08T10:00:00', end: '', where: '', call: true, link: 'https://x.example.com', job: '' }],
      meta: { mail: '2026-11-30 22:04', unfinished: true, run: { ...RUN, state: 'stopped', ended: '2026-11-30 22:34' } }
    }
    for (const given of [data, {}]) {
      const p = page(given)
      p.at('o-all').all('button')[0]?.fire('click')
      p.search('app-search', 'NONE')
      p.search('excl-search', 'EVIL')
      A.deepEqual(said({ ...p.all }).filter(unmarked), [])
    }
    const kindsOf = { task: { task: 'test' }, decision: { employer: 'EVIL' }, fact: { personal: true }, job: {}, general: {} }
    const questions = Object.entries(kindsOf).map(([kind, own], i) => ({
      ...{ id: 'Q' + i, kind, text: 'TEXT', urgent: true, ends: '2026-12-02', source: 'https://x.example.com', detail: 'D' },
      ...{ earlier: { answer: 'A', date: '2026-11-20' }, note: 'NOTE', noted_at: '2026-11-30T09:00:00Z', ...own }
    }))
    const p = await ask([...questions, { ...questions[0], id: 'DONE', done: true }], { Q2: { answer: 'A', at: '' } })
    const check = () => A.deepEqual(said(p.parts).filter(unmarked), [])
    check()
    for (const word of ['«Allow»', '«Allow»', '«Discuss»']) {
      const card = p.parts['list-decision'].children.find((c) => c.className.startsWith('card'))
      card?.all('button').find((b) => b.textContent === word).fire('click')
      check()
      await new Promise((done) => setTimeout(done, 5))
      check()
    }
    for (const sending of ['no_session', 'off']) {
      A.deepEqual(said((await ask(questions, {}, { sending })).parts).filter(unmarked), [])
    }
  },
  // The page's words and colours: a text is 4.5:1 or more on what it stands on, a sign or a bar 3:1, light and dark;
  // no wide table, no fixed width past a phone's, a finger's height for all that is pressed.
  look() {
    const value = (h) =>
      [1, 3, 5]
        .map((i) => parseInt(h.slice(i, i + 2), 16) / 255)
        .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
        .reduce((s, c, i) => s + c * [0.2126, 0.7152, 0.0722][i], 0)
    const css = PAGE.slice(0, PAGE.indexOf('</style>'))
    const colours = [{}, {}] // light, dark
    for (const [, name, ...both] of css.matchAll(/--color-([\w-]+): light-dark\((#[0-9a-f]{6}), (#[0-9a-f]{6})\)/g)) {
      both.forEach((colour, i) => (colours[i][name] = colour))
    }
    const TONES = ['pos', 'wait', 'neg', 'go', 'off', 'warn']
    const PAIRS = [
      ...['bg', 'panel', 'track'].flatMap((on) => ['fg', 'fg-muted'].map((text) => [text, on, 4.5])),
      ...['bg', 'panel', 'accent-tint'].map((on) => ['accent', on, 4.5]),
      ['on-accent', 'accent', 4.5],
      ['fg', 'accent-tint', 4.5],
      ...TONES.flatMap((t) => [
        [t + '-ink', t + '-tint', 4.5],
        ['fg', t + '-tint', 4.5],
        ['on', t, 4.5],
        [t, 'panel', 3]
      ])
    ]
    colours.forEach((of, i) =>
      PAIRS.forEach(([a, b, least]) => {
        const [x, y] = [value(of[a]), value(of[b])].sort((m, n) => n - m)
        A.ok((x + 0.05) / (y + 0.05) >= least, `${i} ${a} on ${b}`)
      })
    )
    const used = new Set([...css.matchAll(/var\(--color-([\w-]+)\)/g)].map((m) => m[1]))
    A.deepEqual(
      [...used].filter((name) => !(name in colours[0])),
      [],
      'every colour that is used is there'
    )
    A.ok(!/#[0-9a-f]{3,6}\b(?=[;, )])/.test(css.replace(/light-dark\(.*\)/g, '')), 'no colour but these')
    A.ok(!/<table|innerHTML|\bd3\.|https?:\/\/(?!www\.w3\.org)[\w.]+\/\S*\.(js|css|woff)/.test(PAGE))
    A.ok(!/(?<!max-)(?<!-)width: ([2-9]\d\d|\d{4,})px/.test(css) && /overflow-wrap: anywhere/.test(css))
    for (const rule of ['.ja-row, summary', '.ja-btn', '.ja-search', '.ja-tab', '.ja-chip', '.ja-only']) {
      const body = css.slice(css.indexOf('\n' + rule + ' {')).split('}')[0]
      A.ok(Number(body.match(/min-height: (\d+)px/)[1]) >= 44, rule)
    }
  }
}
process.exitCode = 1 // a case that never ends holds nothing
Promise.resolve()
  .then(CASES[CASE] || A.fail("no such case"))
  .then(
    () => (process.exitCode = 0),
    (e) => console.error(e.message || e)
  )
