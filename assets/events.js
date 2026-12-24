// The home page's events are already in the page. This hides the ones that have finished and shows more on request.
(() => {
  const $ = (id) => document.getElementById(id);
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
})();
