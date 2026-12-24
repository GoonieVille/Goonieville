// Receives the "Suggest an event" form and saves each suggestion to content/events/ as Pending,
// so it shows up in Pages CMS beside the events we find. Runs on Cloudflare Workers.
// See README.md for the settings.

const LIMITS = { name: 120, start: 10, end: 10, time: 80, venue: 120, town: 60, type: 40, description: 600, link: 300 };

// One line of plain text; the description keeps its line breaks.
const tidy = (value, key) => String(value ?? '').replace(/\r\n/g, '\n')
  .replace(key === 'description' ? /[^\P{C}\n]/gu : /\p{C}/gu, ' ').trim();
const slugify = (s) => s.toLowerCase().replace(/['’]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60);
const isDate = (s) => /^\d{4}-\d\d-\d\d$/.test(s) && !Number.isNaN(Date.parse(s)) && new Date(s).toISOString().startsWith(s);

/** The suggestion as an event for the CMS, or { error } saying what to fix. */
export function toEvent(data, today) {
  const e = {};
  for (const [key, max] of Object.entries(LIMITS)) {
    e[key] = tidy(data[key], key);
    if (e[key].length > max) return { error: `Please shorten the ${key}.` };
  }
  if (!e.name || !e.venue || !e.town || !e.type) return { error: 'Please fill in the name, place, town and type.' };
  if (!isDate(e.start)) return { error: 'Please check the date.' };
  if (e.end === e.start) e.end = '';
  if (e.end && (!isDate(e.end) || e.end < e.start)) return { error: 'Please check the last day.' };
  if ((e.end || e.start) < today) return { error: 'That date has already passed.' };
  const twoYears = `${Number(today.slice(0, 4)) + 2}${today.slice(4)}`;
  if (e.start > twoYears) return { error: 'That date is more than two years away.' };
  if (e.link && !/^https?:\/\/[^\s/]+\.[^\s]+$/i.test(e.link)) return { error: 'Please check the web page address.' };
  return {
    name: e.name, status: 'Pending', on_site: '', start: e.start, end: e.end, time: e.time, venue: e.venue,
    town: e.town, type: e.type, description: e.description, link: e.link, source: '',
    check: 'Suggested by a visitor on the website. Nothing here has been checked.',
  };
}

async function passesSpamCheck(token, request, env) {
  const res = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ secret: env.TURNSTILE_SECRET, response: token, remoteip: request.headers.get('CF-Connecting-IP') }),
  });
  return (await res.json()).success === true;
}

async function saveEvent(event, env) {
  const id = crypto.randomUUID().slice(0, 8);
  const path = `content/events/${event.start}-${slugify(event.name) || 'event'}-${id}.json`;
  const bytes = new TextEncoder().encode(JSON.stringify(event, null, 2) + '\n');
  const res = await fetch(`https://api.github.com/repos/${env.REPO}/contents/${path}`, {
    method: 'PUT',
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: 'application/vnd.github+json',
      'User-Agent': 'goonieville-suggest',
    },
    body: JSON.stringify({ message: 'Add a suggested event as Pending', content: btoa(String.fromCharCode(...bytes)) }),
  });
  if (!res.ok) throw new Error(`GitHub answered ${res.status}`);
}

// What a visitor sees when their browser sends the form itself, because the page's own script didn't run.
function resultPage(status, message, origin) {
  const ok = status === 200;
  const [title, text, back] = ok
    ? ['Thank you!', "We'll check the details. If it's a fit, it will show up on the calendar.", `<a href="${origin}/calendar.html">Back to the calendar</a>`]
    : ['That did not go through', message, "Use your browser's Back button to return to the form."];
  return new Response(`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${title} | Goonieville</title>
<style>body{font:18px/1.5 sans-serif;max-width:34rem;margin:15vh auto;padding:0 1.25rem;color:#12262b}a{color:#0b5560}</style></head>
<body><h1>${title}</h1><p>${text}</p><p>${back}</p></body></html>
`, { status, headers: { 'Content-Type': 'text/html; charset=utf-8' } });
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin');
    const allowed = env.ORIGINS.split(' ').includes(origin);
    const headers = allowed ? { 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Headers': 'Content-Type', Vary: 'Origin' } : {};
    const plainForm = (request.headers.get('Content-Type') || '').startsWith('application/x-www-form-urlencoded');
    const answer = (status, body) => (plainForm && allowed
      ? resultPage(status, body.error, origin)
      : Response.json(body, { status, headers }));

    if (!allowed) return answer(403, { error: 'Not allowed.' });
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers });
    if (request.method !== 'POST') return answer(405, { error: 'Not allowed.' });
    try {
      const body = await request.text();
      if (body.length > 20000) return answer(413, { error: 'That is too long.' });
      let data;
      try { data = plainForm ? Object.fromEntries(new URLSearchParams(body)) : JSON.parse(body); } catch { data = null; }
      if (!data || typeof data !== 'object') return answer(400, { error: 'Please try again.' });
      // Only a robot fills in the hidden box. Say thanks and drop it.
      if (data.fax) return answer(200, { ok: true });
      const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Los_Angeles', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
      const event = toEvent(data, today);
      if (event.error) return answer(400, event);
      if (!await passesSpamCheck(data['cf-turnstile-response'], request, env)) {
        return answer(400, { error: 'The spam check did not finish. Please wait for it and send again. If your browser blocks scripts, allow goonieville.com, challenges.cloudflare.com and goonievilleoregon.workers.dev first.' });
      }
      await saveEvent(event, env);
      return answer(200, { ok: true });
    } catch (err) {
      console.error(err);
      return answer(502, { error: "Sorry, we couldn't save that. Please try again in a few minutes." });
    }
  },
};
