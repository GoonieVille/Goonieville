// Sends the "Suggest an event" form without leaving the page.
(() => {
  const $ = (id) => document.getElementById(id);
  const form = $('suggest');
  const button = form.querySelector('[type=submit]');
  // The note about scripts comes back if the spam check is still missing once the page has loaded.
  const needs = document.querySelector('.needs');
  if (needs) {
    needs.hidden = true;
    addEventListener('load', () => { needs.hidden = Boolean(window.turnstile); });
  }
  const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Los_Angeles', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
  const sorry = "Sorry, that didn't go through. Your answers are still here, so please try again in a minute. If your browser blocks scripts, allow goonievilleoregon.workers.dev first.";
  $('start').min = $('end').min = today;
  $('start').onchange = () => { $('end').min = $('start').value || today; };

  form.onsubmit = async (ev) => {
    ev.preventDefault();
    $('problem').textContent = '';
    if (!form.getAttribute('action')) {
      $('problem').textContent = 'This is a preview, so nothing was sent.';
      return;
    }
    button.disabled = true;
    try {
      const res = await fetch(form.action, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(Object.fromEntries(new FormData(form))),
      });
      if (res.ok) {
        form.reset();
        form.hidden = true;
        $('thanks').hidden = false;
        $('thanks').focus();
      } else {
        $('problem').textContent = (await res.json()).error || sorry;
      }
    } catch {
      $('problem').textContent = sorry;
    }
    button.disabled = false;
    // Each spam check works once.
    window.turnstile?.reset();
  };
  $('another').onclick = () => { $('thanks').hidden = true; form.hidden = false; $('name').focus(); };
})();
