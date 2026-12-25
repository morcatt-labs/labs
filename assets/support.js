/* The names on the Cattdeck receipt. The donation server keeps the list in a page on morcatt.com;
   if it can't be read, the receipt is shown without that part. */
(async () => {
  const SHOW = 5;
  const more = {
    en: n => `Tear off the rest: ${n} more ${n === 1 ? 'line' : 'lines'}`,
    ro: n => `Desfă bonul: încă ${n} ${n === 1 ? 'rând' : n % 100 === 0 || n % 100 >= 20 ? 'de rânduri' : 'rânduri'}`,
    ru: n => `Развернуть чек: ещё ${n} ${{ one: 'строка', few: 'строки' }[new Intl.PluralRules('ru').select(n)] || 'строк'}`,
  };
  const anon = { en: 'no name', ro: 'fără nume', ru: 'без имени' };
  let data;
  try {
    const page = await (await fetch('https://morcatt.com/cattdeck/support/', { credentials: 'omit' })).text();
    data = JSON.parse(page.match(/<script type="application\/json" id="supporters">([\s\S]*?)<\/script>/)[1]);
  } catch { return; }

  const row = (name, url, value) => {
    const div = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd');
    if (typeof url === 'string' && /^https:\/\/(github\.com|ko-fi\.com)\/[\w.-]+$/.test(url)) {
      const a = document.createElement('a');
      a.href = url; a.rel = 'noopener nofollow'; a.textContent = name; dt.append(a);
    } else dt.textContent = name;
    dd.textContent = value;
    if (value === '♥') dd.setAttribute('aria-hidden', 'true');
    div.append(dt, dd);
    return div;
  };
  const list = rows => { const dl = document.createElement('dl'); dl.append(...rows); return dl; };
  const people = (Array.isArray(data.people) ? data.people : [])
    .filter(p => p && typeof p.name === 'string' && p.name.trim())
    .map(p => ({ name: p.name.trim().slice(0, 40), url: p.url }));
  const nameless = Math.max(0, Math.floor(+data.anonymous || 0));
  if (!people.length && !nameless) return;

  for (const lang of ['en', 'ro', 'ru']) {
    const box = document.querySelector(`#${lang} [data-yours]`), rows = () => people.map(p => row(p.name, p.url, '♥'));
    if (people.length) box.append(list(rows().slice(0, SHOW)));
    if (people.length > SHOW) {
      const rest = document.createElement('details'), s = document.createElement('summary');
      s.textContent = more[lang](people.length - SHOW);
      rest.append(s, list(rows().slice(SHOW))); box.append(rest);
    }
    if (nameless) box.append(list([row(anon[lang], null, `× ${nameless}`)]));
    box.hidden = false;
  }
})();
