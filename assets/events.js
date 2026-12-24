// The event lists are already in the page. This hides events that have finished and, on the
// calendar page, runs the month grid and the filters.
(() => {
  const $ = (id) => document.getElementById(id);
  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
    'September', 'October', 'November', 'December'];
  // Today on the coast, whatever the visitor's time zone, as YYYY-MM-DD.
  const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Los_Angeles', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());

  const home = $('coming-up');
  if (home) {
    const items = [...home.children].filter((li) => li.dataset.end >= today);
    [...home.children].forEach((li) => { li.hidden = true; });
    const step = Number(home.dataset.show);
    let shown = 0;
    const showMore = () => {
      items.slice(shown, shown + step).forEach((li) => { li.hidden = false; });
      shown += step;
      $('more').hidden = shown >= items.length;
    };
    showMore();
    $('more').onclick = () => {
      const firstNew = items[shown];
      showMore();
      // Keep keyboard and screen reader users at the first event that was added.
      firstNew.tabIndex = -1;
      firstNew.focus({ preventScroll: true });
    };
    $('none').hidden = items.length > 0;
  }

  const list = $('events');
  if (!list) return;
  [...list.children].forEach((li) => { if (li.dataset.end < today) li.remove(); });
  const all = [...list.children].map((li) => ({ li, ...li.dataset }));
  if (!all.length) { $('none').hidden = false; return; }

  // Months are counted from year 0, so the next one is always + 1.
  const toMonth = (date) => Number(date.slice(0, 4)) * 12 + Number(date.slice(5, 7)) - 1;
  const monthKey = (m) => `${Math.floor(m / 12)}-${String(m % 12 + 1).padStart(2, '0')}`;
  const monthName = (m) => `${MONTHS[m % 12]} ${Math.floor(m / 12)}`;
  const first = toMonth(today);
  const last = Math.max(...all.map((e) => toMonth(e.end)));
  const area = $('area');
  const type = $('type');
  let month = first;
  let day = null;

  const matching = () => all.filter((e) => (!area.value || e.area === area.value) && (!type.value || e.type === type.value));
  const inMonth = (e, m) => toMonth(e.start) <= m && toMonth(e.end) >= m;
  const onDay = (e, d) => e.start <= d && e.end >= d;
  const nextWith = (events, from) => {
    for (let m = from; m <= last; m++) if (events.some((e) => inMonth(e, m))) return m;
    return null;
  };

  function draw() {
    const events = matching();
    const year = Math.floor(month / 12);
    const count = new Date(year, month % 12 + 1, 0).getDate();
    $('month').textContent = monthName(month);
    $('prev').disabled = month <= first;
    $('next').disabled = month >= last;

    const cells = ['S', 'M', 'T', 'W', 'T', 'F', 'S'].map((d) => Object.assign(document.createElement('span'), { textContent: d, ariaHidden: 'true' }));
    for (let i = new Date(year, month % 12, 1).getDay(); i > 0; i--) cells.push(document.createElement('i'));
    for (let n = 1; n <= count; n++) {
      const date = `${monthKey(month)}-${String(n).padStart(2, '0')}`;
      const found = date >= today ? events.filter((e) => onDay(e, date)).length : 0;
      const b = Object.assign(document.createElement('button'), { type: 'button', textContent: n, disabled: !found });
      b.dataset.date = date;
      b.setAttribute('aria-label', `${MONTHS[month % 12]} ${n}, ${found || 'no'} event${found === 1 ? '' : 's'}`);
      if (found) b.setAttribute('aria-pressed', String(day === date));
      cells.push(b);
    }
    $('days').replaceChildren(...cells);

    const shown = events.filter((e) => (day ? onDay(e, day) : inMonth(e, month)));
    all.forEach((e) => { e.li.hidden = !shown.includes(e); });
    $('heading').textContent = day ? `${MONTHS[month % 12]} ${Number(day.slice(8))}` : `All of ${MONTHS[month % 12]}`;
    $('clear').hidden = !(day || area.value || type.value);
    $('none').hidden = shown.length > 0;
    $('none').textContent = 'Nothing listed for this month and these filters.';
    const m = shown.length ? null : nextWith(events, first);
    const later = shown.length ? null : nextWith(events, month + 1) ?? m;
    $('jump').hidden = later === null;
    if (later !== null) {
      $('jump').textContent = `Go to ${monthName(later)}`;
      $('jump').onclick = () => go(later);
    }
  }
  function go(m) { month = m; day = null; draw(); }
  // An address such as calendar.html#long-beach-peninsula opens that area at its next event.
  function fromAddress() {
    const id = location.hash.slice(1);
    if ([...area.options].some((o) => o.value === id)) area.value = id;
    go(nextWith(matching(), first) ?? first);
  }

  $('prev').onclick = () => go(month - 1);
  $('next').onclick = () => go(month + 1);
  $('days').onclick = (ev) => {
    const date = ev.target.dataset.date;
    if (!date) return;
    day = day === date ? null : date;
    draw();
    $('days').querySelector(`[data-date="${date}"]`).focus();
  };
  area.onchange = type.onchange = () => { day = null; draw(); };
  $('clear').onclick = () => { area.value = ''; type.value = ''; day = null; draw(); $('area').focus(); };
  addEventListener('hashchange', fromAddress);
  $('tools').hidden = false;
  fromAddress();
})();
