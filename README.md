# Goonieville.com

A community guide to events, shopping, things to do, places to stay and more in Astoria, Oregon.
Food and drink live on [Astoria.food](https://astoria.food).

It works the way Astoria.food does. Content is edited in [Pages CMS](https://app.pagescms.org), and
saving there starts a GitHub Action that rebuilds the pages.

## Events

Each event is Pending, Approved or Rejected. Only Approved events show on the site, and they drop off
the day after they finish. Keep rejected ones, so the same event isn't suggested twice.

This repository is public, so Pending events and the "What to check" notes can be read here.

In Pages CMS, an open event has Approve and Reject buttons, and the events list has "Approve
selected", which opens a window with a checkbox for each Pending event. They run
`.github/workflows/event-status.yml`. The build keeps that window's checkboxes, in `.pages.yml`, in step
with the Pending events.

## Visits

[GoatCounter](https://goonieville.goatcounter.com) counts visits without cookies, plus clicks on event,
website, directions and Astoria.food links. Browsers that block scripts aren't counted. Early each
Saturday, `.github/workflows/weekly-analytics.yml` puts GoatCounter, Google Search Console and Bing
numbers in `reports/analytics.md`, which David's Saturday morning email includes. The keys it needs are
listed at the top of `scripts/analytics.py`. Reports are public, like the rest of this repository.

`.github/workflows/connect-search-console.yml` is run by hand once, to let the report read Search Console.
Keep the `google….html` file it adds.

## Where things are

- `content/`: everything edited in Pages CMS
- `.pages.yml`: the forms in Pages CMS
- `scripts/`: `build_site.py` gathers the content and `pages.py` holds the page layouts
- `assets/`: styles, scripts, fonts and drawings
- `worker/`: the service behind the "Suggest an event" form
- `*.html`, `sitemap.xml`, `robots.txt`, `images/web/`: built, so don't edit them

## Build it on your computer

    pip install pillow pyyaml
    python scripts/build_site.py
    python scripts/build_site.py --preview /tmp/preview   # also shows Pending events
