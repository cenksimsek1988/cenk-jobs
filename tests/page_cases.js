// The dashboard page on made-up data (0.128.0): the frame's own script, then the page's, in a small document that has
// what they use. usage: node page_cases.js <templates folder> <case> [<index.json of an export>]
// Exit 0: the case holds; else its first difference on stderr, exit 1. The clock is fixed: Tue 1 Dec 2026, 12:00.
const A = require('assert')
const fs = require('fs')
const vm = require('vm')
const [, , TEMPLATES, CASE, EXPORTED] = process.argv
const FRAME = fs.readFileSync(TEMPLATES + '/pages/frame.html', 'utf8')
const PAGE = fs.readFileSync(TEMPLATES + '/dashboard/index.html', 'utf8')
const last = (html) => html.slice(html.lastIndexOf('<script>') + 8, html.lastIndexOf('</script>'))

class El {
  constructor(tag) {
    Object.assign(this, {
      tagName: tag.toUpperCase(),
      childNodes: [],
      attrs: {},
      className: '',
      dataset: {},
      style: {},
      on: {},
      hidden: false,
      open: false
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
    return this.childNodes.map((n) => (typeof n === 'string' ? n : n.textContent)).join('')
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
    return k in this.attrs ? this.attrs[k] : null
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
    return this.children.flatMap((c) => [...(c.tagName === tag.toUpperCase() ? [c] : []), ...c.all(tag)])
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

// The page with this data: at(name) is what a drawing fills, part(id) an element by its id, shown() the tabs' parts
// on the page, tab(id) presses one, search(key, text) types.
const show = (data, hash = '') => {
  const [drawn, parts, inputs] = [{}, {}, {}]
  for (const [, tag, said] of PAGE.slice(PAGE.indexOf('</style>'), PAGE.lastIndexOf('<script>')).matchAll(
    /<(\w+)((?:\s+[\w-]+(?:="[^"]*")?)*)\s*>/g
  )) {
    const n = new El(tag)
    const attrs = Object.fromEntries([...said.matchAll(/([\w-]+)(?:="([^"]*)")?/g)].map((m) => [m[1], m[2] || '']))
    n.hidden = 'hidden' in attrs
    if (attrs.id) parts[attrs.id] = Object.assign(n, { id: attrs.id })
    if (attrs['data-draw']) drawn[attrs['data-draw']] = n
    const search = attrs['data-search']
    if (search) inputs[search] = Object.assign(n, { dataset: { search } })
  }
  const faults = []
  const document = {
    createElement: (t) => new El(t),
    createElementNS: (ns, t) => new El(t),
    getElementById: (id) => (id === 'ja-data' ? { textContent: JSON.stringify(data) } : parts[id] || null),
    querySelectorAll: (sel) => {
      const name = (sel.match(/^\[data-draw="([^"]+)"\]$/) || [])[1]
      return name
        ? drawn[name]
          ? [drawn[name]]
          : []
        : sel.includes('[data-search]')
          ? Object.values(inputs)
          : sel.includes('.ja-fold')
            ? Object.values(parts).filter((p) => p.tagName === 'DETAILS')
            : []
    }
  }
  const links = []
  const box = {
    document,
    location: { hash },
    history: { replaceState: (a, b, url) => links.push(url) },
    console: { error: (name, e) => faults.push(name + ': ' + (e.stack || e)), log() {} }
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
  vm.runInContext(last(FRAME), box)
  vm.runInContext(last(PAGE), box)
  A.deepEqual(faults, [])
  return {
    at: (n) => drawn[n],
    part: (id) => parts[id],
    links,
    win: box,
    lines: (n) => drawn[n].lines(),
    shown: () => ['overview', 'for-you', 'applications', 'more'].filter((id) => !parts[id].hidden),
    tab: (id) => parts['tab-' + id].fire('click'),
    rows: (n) => drawn[n].children.map((c) => c.lines()),
    search: (k, v) => {
      inputs[k].value = v
      inputs[k].fire('input')
    },
    press: (n, i = 0) => drawn[n].all('button')[i].fire('click')
  }
}
const EMPTY = {
  index: [],
  actions: [],
  applications: [],
  steps: [],
  logins: [],
  excluded: [],
  sessions: [],
  calendar: { events: [] }
}
const page = (data, hash) => show(Object.assign({}, EMPTY, data), hash)
const run = (label, problems = []) => ({ index: [{ key: 'meta:run', group: 'meta', label, n: 0 }].concat(problems) })
const app = (id, company, role, stage, applied = '2026-11-20', more = {}) =>
  Object.assign(
    {
      id,
      company,
      role,
      stage,
      applied,
      where: '',
      status: '',
      cv: '',
      folder: '',
      warn: '',
      again: '',
      reminder: '',
      ended: ''
    },
    more
  )
const step = (key, name, state, more = {}) =>
  Object.assign(
    {
      key,
      app: key.split('#')[0],
      step: name,
      state,
      date: '',
      due: '',
      done: '',
      detail: '',
      awaits: '',
      since: '',
      also: []
    },
    more
  )

const CASES = {
  // The last run, under More: its problems by step, each fix after its problem; a run cut short said at the top too.
  problems() {
    const RUN = 'Last run 2026-11-30 19:01 to 19:40: finished, 3 problems. Next: weekdays at 19:00.'
    const FIX = 'searches.py query 146 "<the other titles>"'
    const WANT = [
      RUN,
      'Search: 2',
      'a search found nothing: 146 Java Engineer, Rome ' + FIX,
      'Indeed held the search: 429 run it again tomorrow',
      'Apply: 1',
      "Acme's form asked for a phone number"
    ]
    const made = [
      {
        key: 'problem:2',
        group: 'problem',
        n: 2,
        step: 'apply',
        what: "Acme's form asked for a phone number",
        do: '',
        label: 'x'
      },
      {
        key: 'problem:1',
        group: 'problem',
        n: 1,
        step: 'search',
        what: 'a search found nothing: 146 Java Engineer, Rome',
        do: FIX,
        label: 'x'
      },
      {
        key: 'problem:3',
        group: 'problem',
        n: 3,
        step: 'search',
        what: 'Indeed held the search: 429',
        do: 'run it again tomorrow',
        label: 'x'
      }
    ]
    for (const data of [run(RUN, made), { index: JSON.parse(fs.readFileSync(EXPORTED, 'utf8')) }]) {
      const p = page(data)
      A.deepEqual([p.lines('s-run'), p.lines('run-rows')], [['Last run', '3 problems', '3'], WANT])
      A.equal(
        p
          .at('run-rows')
          .all('span')
          .find((s) => s.textContent === FIX).className,
        'ja-fix'
      )
    }
    const old = page(
      run('Last run: finished, 2 problems.', [
        {
          key: 'problem:1',
          group: 'problem',
          label: 'search: Indeed held the search: 429 -> run it again tomorrow',
          n: 1
        },
        {
          key: 'problem:2',
          group: 'problem',
          label: 'dashboard: check lines: 3',
          n: 2,
          step: null,
          what: null,
          do: null
        }
      ])
    )
    A.deepEqual(
      old.lines('run-rows').slice(1),
      ['Other: 2', 'search: Indeed held the search: 429 -> run it again tomorrow', 'dashboard: check lines: 3'],
      "an older export's row, its label alone"
    )
    const fine = page(run('Last run 2026-11-30 19:01 to 19:40: finished. Next: weekdays at 19:00.'))
    A.deepEqual(fine.lines('s-run'), ['Last run', 'No problems'])
    for (const cut of [
      'Last run 2026-11-30 19:01 to 19:40: failed. Next: x.',
      'Last run started 2026-11-30 19:01: no end recorded. Next: x.'
    ]) {
      const p = page(run(cut))
      A.deepEqual(p.lines('s-run'), ['Last run', 'did not finish'])
      A.match(p.lines('h-when')[0], / · the last run did not finish$/)
    }
    const when = (generated, mail) =>
      page({
        index: [
          { key: 'meta:generated', label: generated },
          { key: 'meta:mail', label: mail }
        ]
      }).lines('h-when')
    A.deepEqual(when('2026-12-01 11:25', '2026-11-30 22:04'), ['Updated 11:25 · mail checked Mon 30 Nov 22:04'])
    A.deepEqual(when('2026-11-30 11:25', 'not yet'), ['Updated Mon 30 Nov 11:25 · mail not checked yet'])
  },
  // The filters: each status with its count, zero ones left out; Open is what was sent and is undecided.
  filters() {
    const stages = [
      'Moving forward',
      'Waiting after a step',
      'Waiting for reply',
      'No answer',
      'Not sent',
      'Rejected',
      'Closed',
      'Declined'
    ]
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
    const pressed = () => chips.filter((c) => c.getAttribute('aria-pressed') === 'true').map((c) => c.dataset.stage)
    A.deepEqual([pressed(), p.rows('app-rows').length], [['open'], 10])
    stages.forEach((s, i) => {
      chips[i + 2].fire('click')
      A.deepEqual([pressed(), p.rows('app-rows').length], [[s], i + 1])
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
    A.deepEqual(
      page({ applications: [app('J1', 'Acme', 'Dev', 'Rejected'), app('J2', 'Acme', 'Dev', 'A new stage')] }).lines(
        'app-filters'
      ),
      ['Open 0', 'All 2', 'Rejected 1', 'A new stage 1']
    )
  },
  // For you: the person's rows alone, the questions first; Claude's own and the sign-ins nothing waits on under More.
  needs() {
    const apps = [app('A1', 'Acme', 'Engineer', 'Waiting for reply'), app('A2', 'Acme', 'Lead', 'Waiting for reply')]
    const PAGE_OF = 'https://claude.ai/artifact/q'
    const own = [
      { key: 'q', app: '', apps: '["A1","A2"]', kind: 'queued', due: '', text: '2 applications prepared, to send' },
      { key: 'w', app: 'A2', kind: 'working', due: '', text: 'filling the form' },
      { key: 't', app: 'A1', kind: 'task', due: '2026-12-09', text: 'online test', link: 'https://example.com/t' },
      { key: 'l', app: 'A2', kind: 'todo', due: '2026-11-21', text: 'reply to the recruiter', link: 'javascript:x' },
      { key: 'i', app: 'A1', kind: 'info', due: '', text: 'Do you hold a licence?', link: PAGE_OF }
    ]
    const index = [{ key: 'meta:questions', label: PAGE_OF }]
    const p = page({ applications: apps, actions: own, index })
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
    const site = (n, jobs) => ({
      id: 'S' + n,
      name: 'Site ' + n,
      kind: 'site',
      status: 'expired',
      needs: 'yes',
      jobs,
      link: `https://s${n}.example.com/`
    })
    const again = (n) => ({
      key: 'login:S' + n,
      app: '',
      login: 'S' + n,
      kind: 'click',
      due: '',
      text: `Sign in again to Site ${n}`
    })
    const many = page({
      applications: apps,
      logins: [site(1, 0), site(2, 2), site(3, 0), { id: 'G', name: 'Mail', kind: 'connector', needs: 'yes', jobs: 0 }],
      actions: [again(1), again(2), again(3), { key: 'g', login: 'G', kind: 'click', due: '', text: 'Reconnect Mail' }]
    })
    A.deepEqual(many.lines('y-tasks'), [
      '2 tasks for you',
      'Sign in',
      'Sign in again to Site 2',
      'Sign in',
      'Sign in',
      'Reconnect Mail'
    ])
    A.deepEqual(many.lines('s-logins'), [
      'Logins',
      '2 need you. 2 sites signed out; nothing waits on them',
      '4'
    ])
    A.deepEqual(
      many.lines('login-rows').filter((x) => / \d$/.test(x) && !/^Site/.test(x)),
      ['Needs you 2', 'Signed out, nothing waits on them 2']
    )
    const none = page({ logins: [site(1, 0)], actions: [again(1), own[0]] })
    A.deepEqual(
      [none.lines('n-you'), none.lines('y-questions')[0], none.lines('y-tasks'), none.lines('o-now').slice(-2)],
      [[], 'Nothing waits on you', [], ['0', 'Questions for you']]
    )
    A.match(show({ index: [] }).lines('y-questions')[0], /^Could not load this: no data/, 'never "nothing"')
  },
  // Overview's Next up: the nearest first, a calendar event on its job's step; a row in Applications says what is next
  // or what is awaited, since when.
  active() {
    const event = (id, day, title, more = {}) =>
      Object.assign(
        {
          id,
          summary: title,
          colorId: '3',
          start: { dateTime: day + 'T10:00:00' },
          end: { dateTime: day + 'T10:30:00' }
        },
        more
      )
    const p = page({
      applications: [
        app('A1', 'Acme', 'Engineer', 'Moving forward'),
        app('A2', 'Acme', 'Lead', 'Moving forward'),
        app('B1', 'Beta', 'Dev', 'Moving forward'),
        app('C1', 'Gamma', 'Dev', 'Waiting after a step'),
        app('D1', 'Delta', 'Dev', 'Waiting for reply'),
        app('E1', 'Eps', 'Dev', 'Rejected', '2026-11-01', { ended: 'yes' }),
        app('F1', 'Zeta', 'Dev', 'Moving forward')
      ],
      steps: [
        step('A1#1', 'Screen', 'done', {
          date: '2026-11-26',
          done: '2026-11-26',
          detail: '2026-11-26 09:00-09:20, done 2026-11-26, Jane Doe',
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
      calendar: {
        events: [
          event('e1', '2026-12-04', 'Job search · Acme', {
            description: '[job-search: A1]',
            hangoutLink: 'https://meet.example.com/a'
          }),
          event('e2', '2026-12-02', 'Job search · Job fair', { location: 'Main street' }),
          event('e3', '2026-12-08', 'Delta', { description: '[job-search: D1]' }),
          event('e4', '2026-12-03', 'Eps', { description: '[job-search: E1]' }),
          event('e5', '2026-12-03', 'Dentist', { colorId: '7' }),
          { id: 'e6', summary: 'Reply due', colorId: '3', start: { date: '2026-12-09' }, end: { date: '2026-12-10' } }
        ]
      }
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
      of(1, 'Moving forward', '2026-11-25'),
      of(1, 'Waiting after a step', '2026-12-01'),
      of(2, 'Rejected', '2026-11-26'),
      of(1, 'Closed', '2026-11-27'),
      of(3, 'Waiting for reply', '2026-12-01'),
      of(2, 'Declined', '2026-11-28'),
      of(4, 'No answer', '2026-11-24'),
      of(5, 'Rejected', '2026-10-01'),
      of(1, 'Not sent', '')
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
    A.equal(cols[6].getAttribute('aria-label'), '18–24 Nov: 4 sent, 4 awaiting answer')
    const week = () => p.at('o-weeks').children[2].lines()
    A.deepEqual(week().slice(0, 2), ['25 Nov – 1 Dec', '10 sent'])
    A.deepEqual(week().slice(2), ['2 positive', '3 awaiting', '3 negative', '2 withdrawn', 'Open these 10'])
    p.tab('overview')
    cols[6].fire('click')
    A.deepEqual([p.shown(), week().slice(0, 2)], [['overview'], ['18–24 Nov', '4 sent']], 'a first tap: its numbers')
    cols[6].fire('click')
    A.deepEqual([p.shown(), count(), p.lines('app-only')], [['applications'], 4, ['Sent 18–24 Nov']], 'then its list')
    cols[5].fire('pointerenter', { pointerType: 'touch' })
    A.equal(week()[0], '18–24 Nov', 'a finger does not hover')
    cols[5].fire('pointerenter', { pointerType: 'mouse' })
    A.deepEqual(week(), ['11–17 Nov', '0 sent', '0 positive', '0 awaiting', '0 negative'])

    const shares = p.win.jaShares
    A.deepEqual(
      [[1, 1, 1], [1, 199], [0, 0], [5, 0], [1, 1, 297, 1]].map((ns) => [...shares(ns)].join(' ')),
      ['34% 33% 33%', '<1% 99%', '0% 0%', '100% 0%', '<1% <1% 99% <1%']
    )
    const quiet = page({ applications: of(1, 'Closed', '2026-11-10') })
    A.deepEqual(quiet.lines('o-week').slice(2), [
      '0',
      'applications sent',
      'The last one was sent 3 weeks ago, Tue 10 Nov.'
    ])
    A.equal(quiet.at('o-week').all('button').length, 0, 'nothing to open')
    const none = page({})
    A.deepEqual(none.lines('o-week').slice(-1), ['None sent yet.'])
    A.deepEqual(none.lines('o-all'), ['All applications', '0', 'sent in all'])
    A.match(show({ index: [] }).lines('o-week')[0], /^Could not load this/)
  },
  // Applications: newest first, 30 at a time; a search counts every status; a tap has the rest of the record.
  applications() {
    const day = (n) => '2026-11-' + String(n + 1).padStart(2, '0')
    const apps = Array.from({ length: 64 }, (_, n) =>
      app('J' + n, 'Acme ' + n, 'Dev', 'Waiting for reply', day(n % 30))
    ).concat([
      app('R1', 'Şirket', 'Lead', 'Rejected', '2026-11-02', {
        where: 'Rome',
        cv: 'Java',
        status: 'rejected on 2026-11-09',
        folder: 'rejected/x',
        warn: 'a finding',
        again: 're-application of J3',
        ended: 'yes'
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
    p.search('q', ' sirket ')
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
      'rejected on 2026-11-09',
      'Place',
      'Rome',
      'CV',
      'Java',
      'Warning',
      'a finding',
      'Sent twice',
      'The first was Dev, sent Wed 4 Nov',
      'Folder',
      'rejected/x',
      'Phone',
      'Thu 5 Nov · Ended'
    ])
    p.at('o-all').all('button')[0].fire('click')
    A.equal(p.win.jaState.q, '', 'a list from Overview is never cut by an old search')
  },
  // The tabs: one shown, by tap, arrow key and address; an address before 0.128.0 opens its part. More: every login,
  // excluded employer and session is there.
  more() {
    const data = {
      logins: [
        {
          id: 'a',
          name: 'Alpha',
          kind: 'site',
          status: 'expired',
          needs: 'yes',
          jobs: 1,
          checked: '2026-12-01 08:00',
          note: 'n',
          link: 'https://a.example.com/'
        },
        { id: 'b', name: 'Beta', kind: 'connector', status: 'connected', stale: 'yes', checked: '2026-11-20 08:00' },
        { id: 'c', name: 'Gamma', kind: 'site', status: 'odd' }
      ],
      excluded: [
        {
          id: 'x',
          employer: 'Acme',
          how: 'Withdrawn',
          by: 'your decision',
          why: 'Defence industry',
          fact: 'sells parts',
          source: 'https://news.example.com/1',
          jobs: 'Dev',
          since: '2026-11-10'
        },
        {
          id: 'y',
          employer: 'Globex',
          how: 'Excluded',
          by: 'your rules',
          why: 'Gambling',
          fact: 'runs a casino',
          source: '',
          jobs: '',
          since: ''
        }
      ],
      sessions: [
        {
          id: 's',
          rank: 1,
          state: 'you',
          title: 'Prep',
          waits: 'an answer',
          apps: [],
          why: 'urgent',
          since: '',
          link: 'https://claude.ai/s'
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
      'odd'
    ])
    A.deepEqual(p.rows('excl-rows'), [
      ['Acme', 'Defence industry · you withdrew'],
      ['Globex', 'Gambling']
    ])
    p.search('xq', 'your rules')
    A.deepEqual([p.rows('excl-rows').length, p.lines('excl-count')], [1, ['1 of 2 employers']])
    A.deepEqual(
      [p.lines('s-sessions'), p.lines('session-rows')],
      [
        ['Sessions', '1 waits on you', '1'],
        ['Wait on you 1', '1. Prep', 'an answer', 'urgent']
      ]
    )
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
      ['do-now', 'for-you'],
      ['calendar', 'overview', 'next-up'],
      ['active', 'overview', 'next-up'],
      ['logins', 'more', 'logins'],
      ['excluded', 'more', 'excluded'],
      ['steps', 'more', 'steps'],
      ['sessions', 'more', 'sessions'],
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
  // The page's words and colours: a text is 4.5:1 or more on what it stands on, a sign or a bar 3:1, light and dark;
  // no wide table, no fixed width past a phone's, a finger's height for all that is pressed.
  look() {
    const value = (h) =>
      [1, 3, 5]
        .map((i) => parseInt(h.slice(i, i + 2), 16) / 255)
        .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
        .reduce((s, c, i) => s + c * [0.2126, 0.7152, 0.0722][i], 0)
    const themes = [
      FRAME.split('@media')[0],
      FRAME.split('@media (prefers-color-scheme: dark)')[1].split('} }')[0],
      FRAME.split(':root[data-theme="dark"]')[1].split('}')[0]
    ]
    const colours = themes.map((css) =>
      Object.fromEntries([...css.matchAll(/--color-([\w-]+): (#[0-9a-f]{6})/g)].map((m) => m.slice(1)))
    )
    A.deepEqual(colours[1], colours[2], 'dark by the device and by choice are one')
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
    const css = PAGE.slice(0, PAGE.indexOf('</style>'))
    const used = new Set([...css.matchAll(/var\(--color-([\w-]+)\)/g)].map((m) => m[1]))
    A.deepEqual(
      [...used].filter((name) => !(name in colours[0])),
      [],
      'every colour the page names is in the frame'
    )
    A.ok(!/#[0-9a-f]{3,6}\b(?=[;, )])/.test(css), 'no colour of its own')
    A.ok(!/<table|innerHTML|\bd3\.|https?:\/\/(?!www\.w3\.org)[\w.]+\/\S*\.(js|css|woff)/.test(PAGE))
    A.ok(!/(?<!max-)(?<!-)width: ([2-9]\d\d|\d{4,})px/.test(css) && /overflow-wrap: anywhere/.test(css))
    for (const rule of ['.ja-row, #dash-root summary', '.ja-btn', '.ja-search', '.ja-tab', '.ja-chip', '.ja-only']) {
      const body = css.slice(css.indexOf('#dash-root ' + rule + ' {')).split('}')[0]
      A.ok(Number(body.match(/min-height: (\d+)px/)[1]) >= 44, rule)
    }
  }
}
try {
  CASES[CASE]()
} catch (e) {
  console.error(e.message || e)
  process.exit(1)
}
