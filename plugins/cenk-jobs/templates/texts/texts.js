// The page's words, in its language; page_texts.py puts this and TEXTS into each page. Days, numbers and plurals are
// written by Intl, for TEXTS.locale.
const TEXTS = JSON.parse(document.getElementById('ja-texts').textContent);
const LOCALE = TEXTS.locale;
const PLURAL = new Intl.PluralRules(LOCALE);
const NUMBER = new Intl.NumberFormat(LOCALE);
const AWAY = new Intl.RelativeTimeFormat(LOCALE, {numeric: 'auto'});
const compare = new Intl.Collator(LOCALE).compare;
const formatOf = (options) => new Intl.DateTimeFormat(LOCALE, options);

// A text by its key, with its {values} in it. One with several forms ({"one": ..., "other": ...}) goes by the value n.
const t = (key, values = {}) => {
  const found = TEXTS[key];
  if (found === undefined) {
    console.error('no text', key);
    return key;
  }
  const text = typeof found === 'string' ? found : found[PLURAL.select(values.n)] || found.other;
  return text.replace(/\{(\w+)\}/g, (all, name) => say(values[name]));
};
// What the scripts send, in words: {code, values}, a text with values of its own; {day} or {time}, by the reader's
// calendar; a number; or a text of the records, as it is.
const say = (said) => {
  if (said === undefined || said === null) return '';
  if (typeof said === 'number') return NUMBER.format(said);
  if (said.code) return t(said.code, said.values);
  if (said.day) return sayDay(said.day);
  return said.time ? sayStamp(said.time) : String(said);
};
// The name of a code; one that no text is known for is shown as it is.
const nameOf = (set, code) => (`${set}.${code}` in TEXTS ? t(`${set}.${code}`) : code);

// Days are "2026-01-08" texts, by the reader's own day: a page opened on Monday says what is late on Monday.
const pad = (n) => String(n).padStart(2, '0');
const ymd = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const today = () => ymd(new Date());
const DAY_MS = 864e5;
const atMidnight = (day) => Date.parse(day + 'T00:00:00Z');
const daysTo = (day) => Math.round((atMidnight(day) - atMidnight(today())) / DAY_MS);
const HOUR = formatOf({hour: '2-digit', minute: '2-digit', hourCycle: 'h23'});
// A day or time that cannot be read is shown as it stands in the record, and stops nothing.
const hm = (d) => (Number.isNaN(+d) ? '' : HOUR.format(d));
const DAY = formatOf({weekday: 'short', day: 'numeric', month: 'short', timeZone: 'UTC'});
const YEARS_DAY = formatOf({weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'});
// "Fri 8 Jan", with its year once it is over half a year away.
const sayDay = (day) => {
  const n = day ? daysTo(day) : NaN;
  return Number.isNaN(n) ? day || '' : (Math.abs(n) > 182 ? YEARS_DAY : DAY).format(atMidnight(day));
};
// "today", "in 11 days", "3 weeks ago".
const sayAway = (day) => {
  const n = daysTo(day);
  if (Number.isNaN(n)) return '';
  return Math.abs(n) < 14 ? AWAY.format(n, 'day') : AWAY.format(Math.round(n / 7), 'week');
};
// A record's time ("2026-01-08 14:25"): the hour alone when it is today's.
const sayStamp = (time) => {
  const [day, hour] = time.split(' ');
  return day === today() ? hour : `${sayDay(day)} ${hour}`;
};
