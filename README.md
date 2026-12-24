# Goonieville.com

A community guide to events, shopping, things to do and places to stay, from Garibaldi, Oregon to
Raymond, Washington. Food and drink live on [Astoria.food](https://astoria.food).

It works the way Astoria.food does. Content is edited in [Pages CMS](https://app.pagescms.org), and
saving there starts a GitHub Action that rebuilds the pages.

## Events

Each event is Pending, Approved or Rejected. Only Approved events show on the site, and they drop off
the day after they finish. Keep rejected ones, so the same event isn't suggested twice.

This repository is public, so Pending events and the "What to check" notes can be read here.

## Where things are

- `content/`: everything edited in Pages CMS
- `.pages.yml`: the forms in Pages CMS
- `scripts/`: `build_site.py` gathers the content and `pages.py` holds the page layouts
- `assets/`: styles, scripts, fonts and drawings
- `worker/`: the service behind the "Suggest an event" form, not set up yet
- `*.html`, `sitemap.xml`, `robots.txt`, `images/web/`: built, so don't edit them

## Build it on your computer

    pip install pillow pyyaml
    python scripts/build_site.py
    python scripts/build_site.py --preview /tmp/preview   # also shows Pending events, tagged
