"""The pages of goonieville.com, as HTML. build_site.py gathers the content and calls render().

Links between pages are relative, so the site works on goonieville.com and on a github.io address.
"""
import hashlib
import html
import json
import os
import re
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://goonieville.com"
FOOD = "https://astoria.food"
GENERATED = "<!-- Built by scripts/build_site.py. Edit the content in Pages CMS, not this file. -->"
STATE = "OR"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
HOME_EVENTS = 6        # shown at first, and added by each "Show more events"
HOME_EVENTS_MAX = 60   # after these, visitors go to the calendar
EVENT_TYPES = ["Arts", "Family", "Festivals", "Markets", "Music", "Outdoors", "Sports", "Talks", "Theater", "Other"]

# The service behind the "Suggest an event" form (see worker/README.md). Neither value is secret.
# While either is empty, the live site has no form and no links to it.
SUGGEST_URL = "https://goonieville-suggest.goonievilleoregon.workers.dev"
TURNSTILE_KEY = "0x4AAAAAAHAJEXsBqttgrlYp"

# Visit counts, without cookies: https://goonieville.goatcounter.com. Read each week by analytics.py.
# While this is empty, nothing is counted.
GOATCOUNTER = "goonieville"


def esc(s):
    return html.escape(str(s or "").strip())


def web_url(u):
    """A typed web address as a safe link; None if it isn't one."""
    u = str(u or "").strip()
    if u and not re.match(r"[a-z][a-z0-9+.-]*:", u, re.I):
        u = "https://" + u
    return u if re.match(r"https?://", u, re.I) else None


def counted(kind, name):
    """Attributes that make GoatCounter count clicks on a link."""
    slug = re.sub(r"[^a-z0-9]+", "-", re.sub(r"['’]", "", str(name).lower())).strip("-")
    return f' data-goatcounter-click="{esc(kind.lower().replace(" ", "-"))}/{slug}" data-goatcounter-title="{esc(kind)}: {esc(name)}"'


def md(s):
    """Escaped text with [links](https://…) and *italics*."""
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', esc(s))
    # Leave any * inside a tag (a web address) alone.
    return "".join(x if x.startswith("<") else re.sub(r"\*([^*]+)\*", r"<em>\1</em>", x)
                   for x in re.split(r"(<[^>]+>)", s))


def paras(s):
    return "".join(f"<p>{md(x)}</p>" for x in re.split(r"\n\s*\n", str(s or "")) if x.strip())


def note_html(s, tag="h2"):
    """The text below a section's listings. A paragraph that starts with ## is a heading."""
    out = []
    for x in re.split(r"\n\s*\n", str(s or "")):
        head = re.match(r"\s*##\s+(.+)", x)
        out.append(f"<{tag}>{esc(head[1])}</{tag}>" if head else paras(x))
    return "".join(out)


def categories(site):
    """What the menu and the home page list: the sections of listings, then More."""
    more = site["more"]
    if more.get("publish", True) is False or not more_parts(more):
        return site["sections"]
    return site["sections"] + [{**more, "id": "more", "name": more.get("heading") or "More"}]


def versioned(name):
    """A script or style sheet's address with its version, so a browser never pairs a new page with an old copy."""
    with open(os.path.join(ROOT, "assets", name), "rb") as f:
        return f"assets/{name}?v={hashlib.sha256(f.read()).hexdigest()[:8]}"


def page(site, name, title, description, body, script=""):
    def link(href, label):
        current = ' aria-current="page"' if href == name else ""
        return f'<a href="{href}"{current}>{esc(label)}</a>'
    nav = "\n".join([link("calendar.html", "Calendar")] + [link(s["id"] + ".html", s["name"]) for s in categories(site)])
    suggest = '<a href="suggest-an-event.html">Suggest an event</a>\n' if site["suggest"] else ""
    # The preview isn't counted.
    count = ("" if site["preview"] or not GOATCOUNTER else
             f'<script data-goatcounter="https://{GOATCOUNTER}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>\n')
    canonical = SITE + "/" + ("" if name == "index.html" else name)
    return f"""<!DOCTYPE html>
<html lang="en">
{GENERATED}
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Goonieville">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<link rel="icon" href="assets/icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{versioned("site.css")}">
</head>
<body>
<a class="skip" href="#main">Skip to the content</a>
<header class="top"><div class="wrap">
<a class="brand" href="index.html">Goonieville</a>
<nav aria-label="Main">
{nav}
<a class="food" href="{FOOD}"{counted("Astoria.food", "menu")}>Food and drink</a>
</nav>
</div></header>
<main id="main">
{body}
</main>
<footer><div class="wrap">
<p>{md(site["home"].get("footer"))}</p>
<div class="links">{suggest}<a href="{FOOD}"{counted("Astoria.food", "footer")}>Eating out? See Astoria.food</a></div>
</div></footer>
{script}{count}</body>
</html>
"""


# ---------- events ----------
def date_parts(e):
    """The month, day and weekday shown beside an event."""
    a, b = e["start"], e["end"]
    mon = MONTHS[a.month - 1][:3]
    if a == b:
        return mon, str(a.day), DAYS[a.weekday()]
    if (a.year, a.month) == (b.year, b.month):
        return mon, f"{a.day}–{b.day}", f"{DAYS[a.weekday()]} to {DAYS[b.weekday()]}"
    return mon, str(a.day), f"to {MONTHS[b.month - 1][:3]} {b.day}"


def event_item(e, hidden=False):
    mon, num, dow = date_parts(e)
    place = ", ".join(x for x in [esc(e.get("venue")), esc(e["town"])] if x)
    link = web_url(e.get("link")) or web_url(e.get("source"))
    small = [esc(e.get("type"))] + ([f'<a href="{esc(link)}"{counted("Event details", e["name"])}>Event details<span class="sr"> for {esc(e["name"])}</span></a>'] if link else [])
    about = f'<div class="about">{paras(e.get("description"))}</div>' if e.get("description") else ""
    return (f'<li class="event" data-start="{e["start"]}" data-end="{e["end"]}" data-type="{esc(e.get("type"))}"{" hidden" if hidden else ""}>'
            f'<div class="date"><span>{mon}</span> <b>{num}</b> <small>{dow}</small></div>'
            f'<div><h3>{esc(e["name"])}</h3>'
            f'<p>{" · ".join(x for x in [esc(e.get("time")), place] if x)}</p>{about}'
            f'<p class="small">{" · ".join(x for x in small if x)}</p></div></li>')


def event_data(events):
    """Event details in the form search engines read."""
    out = []
    for e in events:
        if e.get("status") != "Approved":
            continue
        x = {"@context": "https://schema.org", "@type": "Event", "name": e["name"].strip(),
             "startDate": e["start"].isoformat(), "endDate": e["end"].isoformat(),
             "location": {"@type": "Place", "name": (e.get("venue") or e["town"]).strip(),
                          "address": {"@type": "PostalAddress", "addressLocality": e["town"],
                                      "addressRegion": STATE, "addressCountry": "US"}}}
        if web_url(e.get("link")):
            x["url"] = web_url(e["link"])
        out.append(x)
    if not out:
        return ""
    return f'<script type="application/ld+json">{json.dumps(out, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script>\n'


def home_page(site):
    home, events = site["home"], site["events"]
    # The later ones are hidden until someone asks for more (assets/events.js).
    items = "".join(event_item(e, i >= HOME_EVENTS) for i, e in enumerate(events[:HOME_EVENTS_MAX]))
    cats = "".join(f'<div><h3>{esc(s["name"])}</h3>{paras(s.get("teaser"))}<a class="more" href="{esc(s["id"])}.html">{esc(s.get("link_text") or "See them all")}</a></div>'
                   for s in categories(site))
    body = f"""<section class="hero">
<picture><source media="(max-width: 700px)" srcset="assets/coast-small.svg"><img src="assets/coast.svg" alt="The green Astoria-Megler Bridge crossing the Columbia River toward the Washington hills, with a red cannery on pilings in front"></picture>
<div class="wrap"><h1>{esc(home.get("headline"))}</h1>
<p>{md(home.get("intro"))}</p>
<a class="button gold" href="calendar.html">Open the calendar</a></div>
</section>
<section class="band"><div class="wrap">
<h2>Coming up</h2>
<ul class="events two" id="coming-up" data-show="{HOME_EVENTS}">{items}</ul>
<p id="none"{" hidden" if events else ""}>Nothing on the calendar just yet. Check back soon.</p>
<div class="actions"><button type="button" class="button dark" id="more" hidden>Show more events</button><a class="button outline" href="calendar.html">Open the full calendar</a></div>
</div></section>
<section class="band teal"><div class="wrap cats">{cats}</div></section>
<section class="band yellow"><div class="wrap headrow">
<div><h2>{esc(home.get("food_heading"))}</h2>{paras(home.get("food_text"))}</div>
<a class="button dark" href="{FOOD}"{counted("Astoria.food", "home page")}>Go to Astoria.food</a></div></section>"""
    return page(site, "index.html", "Goonieville: events and things to do in Astoria, Oregon", home.get("intro"),
                body, f'<script src="{versioned("events.js")}"></script>\n')


def annual_band(annual):
    """The list of events that come back every year, below the calendar."""
    if annual.get("publish", True) is False:
        return ""
    items = ""
    for e in annual.get("events") or []:
        name, link = esc(e.get("name")), web_url(e.get("link"))
        if name:
            label = f'<a href="{esc(link)}">{name}</a>' if link else name
            items += f'<li>{label}<span>{esc(e.get("when"))}</span></li>'
    if not items:
        return ""
    return (f'\n<section class="band teal"><div class="wrap"><h2>{esc(annual.get("heading"))}</h2>'
            f'{paras(annual.get("intro"))}<ul class="annual">{items}</ul></div></section>')


def calendar_page(site):
    events = site["events"]
    suggest = ('<p class="ask"><b>Know about something we missed?</b> <a href="suggest-an-event.html">Suggest an event</a></p>\n'
               if site["suggest"] else "")
    types = "".join(f"<option>{esc(t)}</option>" 
                    for t in sorted({e["type"] for e in events if e.get("type")}, key=lambda t: (t == "Other", t)))
    body = f"""<section class="title red"><div class="wrap"><h1>Calendar of events</h1></div></section>
<div class="wrap cal" id="calendar">
{needs_scripts("The month, week and day views need JavaScript. If your browser blocks scripts, please allow goonieville.com. Every event is listed below either way.") if events else ""}<div class="calbar"><h2 id="heading" tabindex="-1" aria-live="polite">Coming up</h2>
<div id="tools" hidden><div class="views" role="group" aria-label="Show by"><button type="button" value="month">Month</button><button type="button" value="week">Week</button><button type="button" value="day">Day</button></div>
<button type="button" id="today">Today</button>
<select id="type" aria-label="Type of event"><option value="">All types</option>{types}</select></div></div>
<div class="board">
<button type="button" id="prev" class="side" hidden></button>
<div id="grid"></div>
<button type="button" id="next" class="side" hidden></button>
<div class="below"><ul class="events" id="events">{"".join(event_item(e) for e in events)}</ul>
<p id="none"{" hidden" if events else ""}>Nothing on the calendar just yet. Check back soon.</p>
<button type="button" id="jump" hidden></button></div>
</div>
{suggest}</div>{annual_band(site["annual"])}"""
    return page(site, "calendar.html", "Calendar of events | Goonieville",
                "Festivals, art walks, talks and other events in Astoria, Oregon.",
                body, event_data(events) + f'<script src="{versioned("calendar.js")}"></script>\n')


def needs_scripts(text):
    # Browsers show this only when scripts are off. NoScript shows it too when it blocks the site.
    return f'<noscript><p class="needs">{text}</p></noscript>\n'


def suggest_page(site):
    if len(site["towns"]) > 1:
        # The first town in the list is picked to start with.
        options = "".join(f'<label><input type="radio" name="town" value="{esc(t)}"{" checked" if i == 0 else ""}> {esc(t)}</label>'
                          for i, t in enumerate(site["towns"]))
        town = f'<fieldset><legend>Town</legend><div class="radios">{options}</div></fieldset>'
    else:
        town = f'<input type="hidden" name="town" value="{esc(site["towns"][0])}">'
    types = "".join(f"<option>{t}</option>" for t in EVENT_TYPES)
    ready = not site["preview"]   # the service only answers goonieville.com
    check = f'<div class="cf-turnstile" data-sitekey="{esc(TURNSTILE_KEY)}"></div>' if ready else '<p class="tag">Preview: this form does not send anything yet.</p>'
    needs = needs_scripts("This form needs JavaScript for its spam check. If your browser blocks scripts, please allow goonieville.com, challenges.cloudflare.com and goonievilleoregon.workers.dev (which receives the form), then reload the page before you fill it in.") if ready else ""
    body = f"""<section class="title red"><div class="wrap"><h1>Suggest an event</h1><p>Know about something happening in Astoria? Tell us, and we'll check it before it goes on the calendar.</p></div></section>
<div class="wrap suggest">
{needs}<form id="suggest" action="{esc(SUGGEST_URL if ready else "")}" method="post">
<label for="name">Name of the event</label><input id="name" name="name" required maxlength="120">
<div class="pair"><div><label for="start">Date</label><input id="start" name="start" type="date" required></div>
<div><label for="end">Last day <span>(if it runs longer than one day)</span></label><input id="end" name="end" type="date"></div></div>
<label for="time">Time <span>(optional)</span></label><input id="time" name="time" maxlength="80" placeholder="5 to 7 pm">
<div class="pair">{town}
<div><label for="type">Type</label><select id="type" name="type" required><option value="">Choose a type</option>{types}</select></div></div>
<label for="venue">Venue or place</label><input id="venue" name="venue" required maxlength="120">
<label for="description">What is it? <span>(optional)</span></label><textarea id="description" name="description" rows="4" maxlength="600"></textarea>
<label for="link">Web page with the details <span>(optional, but it helps us check)</span></label><input id="link" name="link" type="url" maxlength="300" placeholder="https://">
<div class="sr" aria-hidden="true"><label for="fax">Leave this empty</label><input id="fax" name="fax" tabindex="-1" autocomplete="off"></div>
<p class="small">What you send can be seen by the public, even before it is approved, so please leave out private details such as your own phone number or email address.</p>
{check}
<button type="submit" class="button dark">Send suggestion</button>
<p id="problem" role="alert"></p>
</form>
<div id="thanks" tabindex="-1" hidden><h2>Thank you!</h2><p>We'll check the details. If it's a fit, it will show up on the calendar.</p><button type="button" id="another">Suggest another</button></div>
</div>"""
    turnstile = '<script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script>\n' if ready else ""
    return page(site, "suggest-an-event.html", "Suggest an event | Goonieville",
                "Tell us about an event in Astoria, Oregon.", body,
                f'<script src="{versioned("suggest.js")}"></script>\n' + turnstile)


# ---------- listings ----------
def directions(l):
    where = [l["name"], l.get("address"), l.get("town"), STATE]
    return "https://www.google.com/maps/dir/?api=1&destination=" + quote(", ".join(str(x).strip() for x in where if x))


def listing_card(l, section, h="h2"):
    sr = f'<span class="sr"> for {esc(l["name"])}</span>'
    links = []
    if web_url(l.get("website")):
        links.append(f'<a href="{esc(web_url(l["website"]))}"{counted("Website", l["name"])}>Website{sr}</a>')
    if section.get("show_directions"):
        links.append(f'<a href="{esc(directions(l))}"{counted("Directions", l["name"])}>Directions{sr}</a>')
    photo = f'<img src="{esc(quote(l["photo"]))}" alt="{esc(l.get("photo_alt"))}" loading="lazy">' if l.get("photo") else ""
    tag = ' <span class="tag">Recommended</span>' if l.get("recommended") else ""
    if l.get("draft"):   # only in the preview
        tag += ' <span class="tag">Draft</span>'
    return (f'<article>{photo}<p class="small">{esc(l.get("kind"))}</p><{h}>{esc(l["name"])}{tag}</{h}>{paras(l.get("summary"))}'
            f'<p class="small">{esc(", ".join(str(x).strip() for x in [l.get("address"), l.get("town")] if x))}</p>'
            f'<p class="links">{" ".join(links)}</p></article>')


def section_page(site, s):
    items = [l for l in site["listings"] if s["id"] in l["sections"]]
    parts, jump = "", ""
    if s.get("parts"):
        ids = {x["id"] for x in s["parts"]}
        # Anything without a part goes last, so it can't go missing.
        groups = [(x, [l for l in items if l.get("part") == x["id"]]) for x in s["parts"]]
        groups.append(({"name": "And more", "id": "and-more"}, [l for l in items if l.get("part") not in ids]))
        groups = [(x, ls) for x, ls in groups if ls or x.get("note") or x.get("intro")]
        for x, ls in groups:
            cards = "".join(listing_card(l, s, "h3") for l in ls)
            below = f'<div class="note">{note_html(x["note"], "h3")}</div>' if x.get("note") else ""
            parts += (f'<section class="part" id="{esc(x["id"])}"><h2>{esc(x["name"])}</h2>{paras(x.get("intro"))}'
                      + (f'<div class="cards">{cards}</div>' if cards else "") + f"{below}</section>")
        jump = ('<nav class="jump" aria-label="On this page">' + " ".join(f'<a href="#{esc(x["id"])}">{esc(x["name"])}</a>' for x, _ in groups)
                + "</nav>")
    else:
        parts = '<div class="cards">' + ("".join(listing_card(l, s) for l in items) or "<p>Nothing listed here yet.</p>") + "</div>"
    note = f'<div class="note">{note_html(s.get("note"))}</div>' if s.get("note") else ""
    body = f"""<section class="title"><div class="wrap"><h1>{esc(s["name"])}</h1>{paras(s.get("intro"))}</div></section>
<div class="wrap listings">{jump}{parts}{note}</div>"""
    return page(site, s["id"] + ".html", f'{s["name"]} | Goonieville', s.get("teaser") or s.get("intro"), body)


# ---------- More ----------
def more_parts(more):
    return [x for x in more.get("pages") or [] if x.get("publish", True) is not False]


def more_text(x):
    """The paragraphs and bullets of one part of the More page."""
    bullets = "".join(f"<li>{md(i)}</li>" for i in x.get("items") or [] if str(i or "").strip())
    return "".join(paras(t) for t in x.get("paragraphs") or []) + (f"<ul>{bullets}</ul>" if bullets else "")


def more_page(site):
    more = site["more"]
    name = more.get("heading") or "More"
    intro = "".join(paras(t) for t in more.get("intro") or [])
    parts = ""
    for x in more_parts(more):
        parts += f'<section><h2>{esc(x.get("heading"))}</h2>{more_text(x)}'
        parts += "".join(f'<h3>{esc(y.get("heading"))}</h3>{more_text(y)}' for y in x.get("sub_sections") or [])
        parts += "</section>"
    body = f"""<section class="title"><div class="wrap"><h1>{esc(name)}</h1>{intro}</div></section>
<div class="wrap morepage">{parts}</div>"""
    return page(site, "more.html", f"{name} | Goonieville", more.get("teaser") or "More about Astoria, Oregon.", body)


def render(site):
    """All the files that make up the site: name -> text."""
    files = {"index.html": home_page(site), "calendar.html": calendar_page(site)}
    if site["suggest"]:
        files["suggest-an-event.html"] = suggest_page(site)
    for s in site["sections"]:
        files[s["id"] + ".html"] = section_page(site, s)
    if len(categories(site)) > len(site["sections"]):
        files["more.html"] = more_page(site)
    urls = "".join(f"<url><loc>{SITE}/{'' if n == 'index.html' else n}</loc></url>\n" for n in files)
    files["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
    files["robots.txt"] = f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n"
    return files
