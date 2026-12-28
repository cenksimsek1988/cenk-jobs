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
  fire(type) {
    ;(this.on[type] || []).forEach((f) => f())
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

// The page with this data: at(name) is what a drawing fills, part(id) a section or fold, search(key, text) types.
const show = (data, hash = '') => {
  const drawn = Object.fromEntries(
    [...PAGE.matchAll(/<(\w+)[^>]*?data-draw="([^"]+)"/g)].map((m) => [m[2], new El(m[1])])
  )
  const parts = Object.fromEntries(
    [...PAGE.matchAll(/<(section|details)[^>]*? id="([^"]+)"/g)].map((m) => {
      const n = drawn[m[2] === 'sessions' ? 'sessions-fold' : ''] || new El(m[1])
      return [m[2], Object.assign(n, { id: m[2] })]
    })
  )
  const inputs = Object.fromEntries(
    [...PAGE.matchAll(/data-search="([^"]+)"/g)].map((m) => {
      const n = new El('input')
      n.dataset.search = m[1]
      return [m[1], n]
    })
  )
  const faults = []
  const document = {
    createElement: (t) => new El(t),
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
  // The run's problems: one quiet line that unfolds them by step, each fix after its problem.
  problems() {
    const RUN = 'Last run 2026-11-30 19:01 to 19:40: finished, 3 problems. Next: weekdays at 19:00.'
    const FIX = 'searches.py query 146 "<the other titles>"'
    const WANT = [
      '3 problems in the last run',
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
      A.deepEqual(p.lines('h-run'), [WANT[0]])
      const fold = p.at('h-run').children[0]
      fold.open = true
      fold.fire('toggle')
      A.deepEqual(p.lines('h-run'), WANT)
      A.equal(
        p
          .at('h-run')
          .all('span')
          .find((s) => s.textContent === FIX).className,
        'ja-fix'
      )
      vm.runInContext("dash.draw('h-run')", p.win)
      A.deepEqual(p.lines('h-run'), WANT, 'a redraw keeps it open')
      A.deepEqual(p.lines('foot-run'), [RUN])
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
    old.at('h-run').children[0].open = true
    A.deepEqual(
      old.lines('h-run').slice(2),
      ['Other: 2', 'search: Indeed held the search: 429 -> run it again tomorrow', 'dashboard: check lines: 3'],
      "an older export's row, its label alone"
    )
    A.deepEqual(
      page(run('Last run 2026-11-30 19:01 to 19:40: finished. Next: weekdays at 19:00.')).lines('h-run'),
      []
    )
    for (const cut of [
      'Last run 2026-11-30 19:01 to 19:40: failed. Next: x.',
      'Last run started 2026-11-30 19:01: no end recorded. Next: x.'
    ]) {
      A.deepEqual(page(run(cut)).lines('h-run'), ['The last run did not finish'])
    }
    const when = page({
      index: [
        { key: 'meta:generated', label: '2026-12-01 11:25' },
        { key: 'meta:mail', label: '2026-11-30 22:04' }
      ]
    })
    A.deepEqual(when.lines('h-when'), ['Updated 11:25 · mail checked Mon 30 Nov 22:04'])
    A.deepEqual(
      page({
        index: [
          { key: 'meta:generated', label: '2026-11-30 11:25' },
          { key: 'meta:mail', label: 'not yet' }
        ]
      }).lines('h-when'),
      ['Updated Mon 30 Nov 11:25 · mail not checked yet']
    )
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
      'Moving forward 1',
      'Waiting after a step 2',
      'Waiting for a reply 3',
      'No answer 4',
      'Not sent 5',
      'Rejected 6',
      'Closed 7',
      'Declined 8',
      'All 36'
    ])
    const chips = p.at('app-filters').children
    const pressed = () => chips.filter((c) => c.getAttribute('aria-pressed') === 'true').map((c) => c.dataset.stage)
    A.deepEqual([pressed(), p.rows('app-rows').length], [['open'], 10])
    stages.forEach((s, i) => {
      chips[i + 1].fire('click')
      A.deepEqual([pressed(), p.rows('app-rows').length], [[s], i + 1])
      const marks = p
        .at('app-rows')
        .children[0].all('span')
        .filter((x) => x.className.startsWith('ja-mark'))
      A.deepEqual(
        marks.map((m) => m.textContent),
        [chips[i + 1].textContent.replace(/ \d+$/, '')],
        'the status is a word'
      )
    })
    A.deepEqual(
      page({ applications: [app('J1', 'Acme', 'Dev', 'Rejected'), app('J2', 'Acme', 'Dev', 'A new stage')] }).lines(
        'app-filters'
      ),
      ['Open 0', 'Rejected 1', 'A new stage 1', 'All 2']
    )
  },
  // Needs you: the person's rows alone, what then for whom and by when; Claude's under one line; five first.
  needs() {
    const apps = [app('A1', 'Acme', 'Engineer', 'Waiting for reply'), app('A2', 'Acme', 'Lead', 'Waiting for reply')]
    const own = [
      { key: 'q', app: '', apps: '["A1","A2"]', kind: 'queued', due: '', text: '2 applications prepared, to send' },
      { key: 'w', app: 'A2', kind: 'working', due: '', text: 'filling the form' },
      { key: 't', app: 'A1', kind: 'task', due: '2026-12-09', text: 'online test', link: 'https://example.com/t' },
      { key: 'l', app: 'A2', kind: 'todo', due: '2026-11-21', text: 'reply to the recruiter', link: 'javascript:x' }
    ]
    const p = page({ applications: apps, actions: own })
    A.deepEqual(p.rows('do-rows'), [
      ['online test', 'Task · Acme – Engineer · due Wed 9 Dec (in 8 days)'],
      ['reply to the recruiter', 'Past due · Acme – Lead · was due Sat 21 Nov (10 days ago)']
    ])
    A.deepEqual(
      p
        .at('do-rows')
        .all('a')
        .map((a) => a.href),
      ['https://example.com/t'],
      'the row is the link, a web one only'
    )
    A.deepEqual(p.lines('do-claude'), ["Claude's own work: 1 in progress, 1 queued"])
    p.at('do-claude').children[0].open = true
    A.deepEqual(p.lines('do-claude').slice(1), [
      'filling the form',
      'In progress · Acme – Lead',
      '2 applications prepared, to send',
      "Claude's next · Acme – Engineer; Acme – Lead"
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
    const again = (n, more = '') => ({
      key: 'login:S' + n,
      app: '',
      login: 'S' + n,
      kind: 'click',
      due: '',
      text: `Sign in again to Site ${n}${more}`
    })
    const todo = (n) => ({ key: 'n' + n, app: 'A1', kind: 'todo', due: '', text: 'thing ' + n })
    const many = page({
      applications: apps,
      logins: [site(1, 0), site(2, 0), site(3, 0), { id: 'G', name: 'Mail', kind: 'connector', jobs: 0 }],
      actions: [
        again(1),
        again(2),
        { key: 'g', login: 'G', kind: 'click', due: '', text: 'Reconnect Mail' },
        again(3),
        ...[1, 2, 3, 4, 5].map(todo)
      ]
    })
    const names = () => many.rows('do-rows').map((r) => r[0])
    A.deepEqual(names(), ['Reconnect Mail', 'thing 1', 'thing 2', 'thing 3', 'thing 4'])
    A.deepEqual([many.lines('n-do'), many.lines('do-more')], [['7'], ['Show all 7']])
    many.press('do-more')
    A.deepEqual(names().slice(5), ['thing 5', 'Sign in again: 3 sites'], 'sites nothing waits on: one row, last')
    A.equal(many.at('do-more').children[0].getAttribute('aria-expanded'), 'true')
    A.deepEqual(
      many
        .at('do-rows')
        .lastChild.all('a')
        .map((a) => [a.textContent, a.href]),
      [1, 2, 3].map((n) => ['Site ' + n, `https://s${n}.example.com/`])
    )
    many.press('do-more')
    A.equal(names().length, 5)
    const waits = page({
      logins: [site(1, 2), site(2, 0)],
      actions: [again(1, ' (2 applications wait on it), then tell Claude'), again(2), todo(1)]
    })
    A.deepEqual(waits.rows('do-rows')[0], ['Sign in again: 2 sites', '2 applications wait on them'])
    A.deepEqual(
      [page({}).lines('do-rows'), page({}).lines('do-claude'), page({}).lines('n-do')],
      [['Nothing needs you right now.'], [], []]
    )
    A.match(
      show({ index: [] }).lines('do-rows')[0],
      /^Could not load this: no data/,
      'data the page lacks is never "nothing"'
    )
  },
  // Active: the next step first, a calendar event on its job's step; what waits after a step apart, since when.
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
        app('E1', 'Eps', 'Dev', 'Rejected', '2026-11-01', { ended: 'yes' })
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
        })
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
    A.deepEqual(p.rows('active-rows'), [
      ['Job fair, Wed 2 Dec 10:00', 'tomorrow'],
      ['Acme', 'Call, Fri 4 Dec 10:00', 'in 3 days'],
      ['Delta', 'Delta, Tue 8 Dec 10:00', 'in 7 days'],
      ['Reply due, Wed 9 Dec', 'in 8 days'],
      ['Beta', 'Talk, no date yet']
    ])
    A.equal(p.at('active-rows').children[3].children[0].tagName, 'DIV', 'nothing more to show: it does not unfold')
    const acme = p.at('active-rows').children[1]
    acme.children[0].open = true
    A.deepEqual(acme.lines().slice(3), [
      'Engineer; Lead',
      'Fri 4 Dec 10:00–10:30 · Video call Join the call',
      'Screen',
      'Thu 26 Nov 09:00–09:20 · Done',
      'Jane Doe',
      'Call',
      'Fri 4 Dec · Upcoming'
    ])
    A.deepEqual(p.lines('held-rows'), [
      'Waiting after a step 1',
      'Gamma',
      'feedback',
      'Since Sun 22 Nov (9 days ago)'
    ])
    A.deepEqual([p.lines('n-steps'), p.at('step-rows').all('li').length], [['4'], 4])
    A.deepEqual([page({}).lines('active-rows'), page({}).lines('held-rows')], [['No process has a next step.'], []])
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
      [n(), p.lines('app-count'), p.rows('app-rows')[0][1]],
      [30, ['Newest first, 30 of 64 shown'], 'sent Mon 30 Nov']
    )
    p.press('app-more')
    A.deepEqual([n(), El.focused.tagName, p.lines('app-more')], [60, 'SUMMARY', ['Show 4 more']])
    p.press('app-more')
    A.deepEqual([n(), p.lines('app-more'), new Set(p.rows('app-rows').map((r) => r[0])).size], [64, [], 64])
    p.search('q', ' sirket ')
    A.deepEqual(
      [p.lines('app-rows'), p.lines('app-filters')],
      [['Nothing here matches "sirket".'], ['Open 0', 'Waiting for a reply 0', 'Rejected 1', 'All 1']]
    )
    A.deepEqual(p.lines('app-more'), ['Show the 1 match in all applications'])
    p.press('app-more')
    const row = p.at('app-rows').children[0]
    row.children[0].open = true
    A.deepEqual(row.lines(), [
      'Şirket',
      'sent Mon 2 Nov',
      'Lead',
      'Rejected · Warning · Sent twice',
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
  },
  // More: every login, excluded employer and session is there; an address opens its part.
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
      'Signed out · 1 application waits · checked 08:00',
      'n',
      'Connected 1',
      'Beta',
      'Connected · connector · not checked since Fri 20 Nov 08:00',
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
      [p.part('sessions').hidden, p.lines('session-rows')],
      [false, ['Wait on you 1', '1. Prep', 'an answer', 'urgent']]
    )
    A.equal(page({}).part('sessions').hidden, true)
    for (const [hash, id] of [
      ['do-now', 'do-now'],
      ['calendar', 'active'],
      ['applications', 'applications'],
      ['logins', 'logins'],
      ['excluded', 'excluded'],
      ['steps', 'steps'],
      ['sessions', 'sessions']
    ]) {
      const q = page(data, '#' + hash)
      A.deepEqual([El.scrolled, q.part(id).tagName !== 'DETAILS' || q.part(id).open], [id, true], hash)
    }
    p.part('logins').open = true
    p.part('logins').fire('toggle')
    A.deepEqual(p.links, ['#logins'])
  },
  // The page's words and colours: a status or link colour is 3:1 or more on the page, a text 4.5:1, light and dark;
  // no wide table, no tab, no fixed width past a phone's.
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
    themes.forEach((css, i) => {
      const of = (name) => css.match(new RegExp(`--color-${name}: (#[0-9a-f]{6})`))[1]
      const ratio = (name) => {
        const [x, y] = [value(of(name)), value(of('bg'))].sort((a, b) => b - a)
        return (x + 0.05) / (y + 0.05)
      }
      for (const [name, least] of [
        ['fg', 4.5],
        ['fg-muted', 4.5],
        ['ok', 3],
        ['warn', 3],
        ['bad', 3]
      ])
        A.ok(ratio(name) >= least, `${i} ${name} ${ratio(name)}`)
    })
    A.ok(!/<table|role="tab"|innerHTML|ja-tile|\bd3\./.test(PAGE))
    const css = PAGE.slice(0, PAGE.indexOf('</style>'))
    A.ok(!/(?<!max-)(?<!-)width: ([2-9]\d\d|\d{4,})px/.test(css) && /overflow-wrap: anywhere/.test(css))
    for (const rule of ['.ja-row, #dash-root summary', '.ja-btn', '.ja-search']) {
      A.match(css.slice(css.indexOf('#dash-root ' + rule + ' {')).split('}')[0], /min-height: 44px/, rule)
    }
  }
}
try {
  CASES[CASE]()
} catch (e) {
  console.error(e.message || e)
  process.exit(1)
}
