# Goonieville.com

A community guide to events, shopping, things to do, places to stay and more in Astoria, Oregon.
Food and drink live on [Astoria.food](https://astoria.food).

It works the way Astoria.food does. Content is edited in [Pages CMS](https://app.pagescms.org), and
saving there starts a GitHub Action that rebuilds the pages.

## Listings and events

They are edited in the shared database, the private repository `GoonieVille/North-Coast-Database`, together with
the places on Astoria.food. It sends its Approved events and published listings here, into `content/events/` and
`content/listings/`. Edits made to those two folders here are overwritten.

Events drop off the site the day after they finish.

## Where things are

- `content/`: the site's own wording, edited in Pages CMS, and what the shared database sends
- `.pages.yml`: the forms in Pages CMS
- `scripts/`: `build_site.py` gathers the content and `pages.py` holds the page layouts
- `assets/`: styles, scripts, fonts and drawings
- `worker/`: the service behind the "Suggest an event" form
- `*.html`, `sitemap.xml`, `robots.txt`, `images/web/`: built, so don't edit them

## Build it on your computer

    pip install pillow
    python scripts/build_site.py
    python scripts/build_site.py --preview /tmp/preview
