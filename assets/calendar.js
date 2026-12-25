// Turns the event list on the calendar page into a month, week and day calendar.
// Without this script, the page is the plain list.
(() => {
  const $ = (id) => document.getElementById(id);
  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
    'September', 'October', 'November', 'December'];
  const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  const CHIPS = 3;   // events named in one month square; the rest are "+2 more"

  // Dates are YYYY-MM-DD strings, which sort and compare as they are.
  const text = (d) => d.toISOString().slice(0, 10);
  const plus = (date, days) => { const d = new Date(date); d.setUTCDate(d.getUTCDate() + days); return text(d); };
  const monthStart = (date) => `${date.slice(0, 7)}-01`;
  const plusMonths = (date, n) => { const d = new Date(monthStart(date)); d.setUTCMonth(d.getUTCMonth() + n); return text(d); };
  const weekday = (date) => new Date(date).getUTCDay();
  const weekStart = (date) => plus(date, -weekday(date));
  const year = (date) => date.slice(0, 4);
  const dayNumber = (date) => Number(date.slice(8));
  const monthName = (date) => MONTHS[Number(date.slice(5, 7)) - 1];
  // Today on the coast, whatever the visitor's time zone.
  const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Los_Angeles', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());

  const list = $('events');
  if (!list) return;
  [...list.children].forEach((li) => { if (li.dataset.end < today) li.remove(); });
  const all = [...list.children].map((li) => ({
    li, ...li.dataset, name: li.querySelector('h3').textContent, about: li.querySelector('h3 + p').textContent,
  }));
  if (!all.length) { $('none').hidden = false; return; }

  // Finished events leave the site, so the calendar starts at this month. It ends a year ahead, or at the last event.
  const min = monthStart(today);
  const lastEnd = all.reduce((a, e) => (e.end > a ? e.end : a), today);
  const max = [plusMonths(today, 13), plusMonths(lastEnd, 1)].sort()[1];
  let view = 'month';
  let date = today;

  const matching = () => all.filter((e) => !$('type').value || e.type === $('type').value);
  const within = (events, from, to) => events.filter((e) => e.start <= to && e.end >= from);
  /** The first and last day on show. */
  function range(v = view, d = date) {
    if (v === 'day') return [d, d];
    if (v === 'week') return [weekStart(d), plus(weekStart(d), 6)];
    return [monthStart(d), plus(plusMonths(d, 1), -1)];
  }
  function title([from, to]) {
    if (view === 'month') return `${monthName(from)} ${year(from)}`;
    if (view === 'day') return `${DAYS[weekday(from)]}, ${monthName(from)} ${dayNumber(from)}, ${year(from)}`;
    const a = `${monthName(from)} ${dayNumber(from)}`;
    if (from.slice(0, 7) === to.slice(0, 7)) return `${a} to ${dayNumber(to)}, ${year(to)}`;
    return `${a}${year(from) === year(to) ? '' : `, ${year(from)}`} to ${monthName(to)} ${dayNumber(to)}, ${year(to)}`;
  }

  function make(tag, className, content, props) {
    const node = Object.assign(document.createElement(tag), { className, ...props });
    node.append(...[content].flat());
    return node;
  }
  const button = (className, content, onclick) => make('button', className, content, { type: 'button', onclick });

  function drawDay(day, events) {
    // Newest start first, so a month-long show doesn't push the day's own events into "more".
    const found = within(events, day, day).sort((a, b) => b.start.localeCompare(a.start));
    const open = () => go('day', day);
    const number = button('number', view === 'week'
      ? [make('span', '', DAYS[weekday(day)].slice(0, 3)), ' ', make('b', '', String(dayNumber(day)))]
      : String(dayNumber(day)), open);
    number.setAttribute('aria-label', `${DAYS[weekday(day)]}, ${monthName(day)} ${dayNumber(day)}, ${found.length || 'no'} event${found.length === 1 ? '' : 's'}`);
    if (day === today) number.setAttribute('aria-current', 'date');
    const cell = make('div', `day${day < today ? ' past' : ''}`, number);
    const most = view === 'week' || found.length <= CHIPS ? found.length : CHIPS - 1;
    found.slice(0, most).forEach((e) => {
      cell.append(button('chip', view === 'week' ? [make('b', '', e.name), make('span', '', e.about)] : e.name, open));
    });
    if (found.length > most) cell.append(button('chip rest', `+${found.length - most} more`, open));
    // On a phone, month squares have room for dots only.
    if (view === 'month' && found.length) {
      const dots = make('span', 'dots', found.slice(0, CHIPS).map(() => make('i', '', '')));
      dots.ariaHidden = 'true';
      cell.append(dots);
    }
    return cell;
  }

  function draw() {
    const events = matching();
    const [from, to] = range();
    const found = within(events, from, to);
    $('calendar').dataset.view = view;
    $('heading').textContent = title([from, to]);
    document.querySelectorAll('.views button').forEach((b) => b.setAttribute('aria-pressed', String(b.value === view)));
    $('prev').setAttribute('aria-label', `Previous ${view}`);
    $('next').setAttribute('aria-label', `Next ${view}`);
    $('prev').disabled = from <= min;
    $('next').disabled = plus(to, 1) >= max;
    $('today').disabled = from <= today && to >= today;

    const cells = [];
    if (view === 'month') {
      DAYS.forEach((d) => cells.push(make('span', 'dow', d.slice(0, 3), { ariaHidden: 'true' })));
      for (let i = weekday(from); i > 0; i--) cells.push(make('i', 'blank', ''));
    }
    if (view !== 'day') for (let d = from; d <= to; d = plus(d, 1)) cells.push(drawDay(d, events));
    if (view === 'month') for (let i = weekday(to); i < 6; i++) cells.push(make('i', 'blank', ''));
    $('grid').replaceChildren(...cells);

    all.forEach((e) => { e.li.hidden = !found.includes(e); });
    $('none').hidden = found.length > 0;
    $('none').textContent = `Nothing listed for this ${view}${$('type').value ? ' and type' : ''}.`;
    const later = found.length ? null : events.find((e) => e.start > to) ?? events[0];
    $('jump').hidden = !later;
    if (later) {
      const start = later.start < today ? today : later.start;
      $('jump').textContent = `Go to ${later.name}, ${monthName(start)} ${dayNumber(start)}`;
      $('jump').onclick = () => go(view, start);
    }
  }

  /** Show a view of a date. Opening another view can be undone with the browser's Back button. */
  function go(v, d) {
    const change = v !== view;
    view = v;
    date = d < min ? min : d;
    draw();
    history[change ? 'pushState' : 'replaceState']({ calendar: [view, date] }, '');
    if (change) {
      $('heading').focus({ preventScroll: true });
      $('heading').scrollIntoView({ block: 'nearest' });
    }
  }
  addEventListener('popstate', (ev) => {
    if (!ev.state?.calendar) return;
    [view, date] = ev.state.calendar;
    draw();
  });

  /** In a new month, start from its first event, so Week and Day open on something. */
  function inMonth(d) {
    const [from, to] = range('month', d);
    if (from <= today && to >= today) return today;
    const next = within(matching(), from, to)[0];
    return next && next.start > from ? next.start : from;
  }
  function step(n) {
    if (view === 'month') go(view, inMonth(plusMonths(date, n)));
    else go(view, plus(date, view === 'week' ? 7 * n : n));
  }

  $('prev').onclick = () => step(-1);
  $('next').onclick = () => step(1);
  $('today').onclick = () => go(view, today);
  $('type').onchange = draw;
  document.querySelectorAll('.views button').forEach((b) => { b.onclick = () => go(b.value, date); });
  document.querySelectorAll('#tools, #prev, #next').forEach((x) => { x.hidden = false; });
  $('calendar').classList.add('on');
  // Open on this month, or on the first month that has something coming up.
  if (!within(all, today, range()[1]).length) date = all[0].start;
  if (history.state?.calendar) [view, date] = history.state.calendar;
  go(view, date);
})();
