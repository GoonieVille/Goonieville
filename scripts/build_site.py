"""Build goonieville.com from the Pages CMS content.

Inputs (all edited in Pages CMS)
- content/home.json      home page wording and the footer
- content/towns.json     the towns the site covers (the Town picker's choices)
- content/sections.json  the listing pages (Shopping, Things to do…), in menu order
- content/listings/*.json  one file per shop, hotel or thing to do
- content/more.json      the More page: an intro and its parts, each with text, bullets and sub-sections
- content/annual.json    the yearly events listed below the calendar
- content/events/*.json    one file per event, each Pending, Approved or Rejected

Outputs (never edit these by hand)
- index.html, calendar.html and one page per published section, plus sitemap.xml and robots.txt.
  Only Approved events that haven't finished are on them.
- images/web/  smaller copies of the uploaded photos

Housekeeping it does in content/ and .pages.yml:
- fills the read-only columns: Section(s), Status and Last updated on listings, On the site on events
- gives a new section, or part of one, an id
- keeps the Sections, Part and Town pickers in step with content/sections.json and content/towns.json,
  and the event Type picker with EVENT_TYPES in pages.py
- lists the Pending events as checkboxes for the "Approve selected" button

    python scripts/build_site.py                    build the site
    python scripts/build_site.py --preview FOLDER   build a copy in FOLDER that also shows Pending
                                                    events, draft listings and the
                                                    "Suggest an event" form; changes nothing else
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
from zoneinfo import ZoneInfo

import pages

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.datetime.now(ZoneInfo("America/Los_Angeles")).date()
RESERVED_IDS = {"index", "calendar", "suggest-an-event", "more"}   # these pages already exist


def p(*parts):
    return os.path.join(ROOT, *parts)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write(path, text):
    """Write a file only if its text changed."""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return True


def save(path, data):
    return write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


# How the "Suggest an event" service (worker/suggest.js) marks what visitors send in.
VISITOR = "Suggested by a visitor on the website."

# The button above the Events list in Pages CMS. Its window has a checkbox for each Pending event.
APPROVE_SELECTED = {
    "name": "approve-selected", "label": "Approve selected", "icon": "CheckmarkCircle02",
    "workflow": "event-status.yml", "ref": "main", "scope": "collection",
    "confirm": {
        "title": "Approve selected events",
        "message": "Tick the events to approve. They go on the site within a minute or two. The rest stay Pending.",
        "button": "Approve selected",
    },
}


def text(x):
    return str(x or "").strip()


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"['’]", "", text(s).lower())).strip("-")


def day(v):
    try:
        return datetime.date.fromisoformat(text(v)[:10])
    except ValueError:
        return None


def give_ids(items, used, base_name):
    """Give each new section or part an id, which then never changes."""
    used = set(used)
    for x in items:
        if not text(x.get("id")) or x["id"] in used:
            base = slugify(x.get("name")) or base_name
            x["id"], n = base, 2
            while x["id"] in used:
                x["id"], n = f"{base}-{n}", n + 1
        used.add(x["id"])


def load_sections(housekeeping):
    """The sections, in menu order, each with any parts its page is split into."""
    path = p("content", "sections.json")
    cfg = load(path)
    give_ids(cfg["sections"], RESERVED_IDS, "section")
    # Part ids are kept apart from each other across all the pages, because the Part picker lists them together.
    give_ids([x for sec in cfg["sections"] for x in sec.get("parts") or []], {"main"}, "part")
    if housekeeping:
        save(path, cfg)
    return cfg["sections"]


def tick_name(path):
    """An event's name in the "Approve selected" window. Made from its file name, so it holds no visitor's text."""
    return "event_" + hashlib.sha256(os.path.basename(path).encode()).hexdigest()[:12]


def pending_ticks():
    """One checkbox for each Pending event that isn't over, soonest first."""
    ticks = []
    for path in glob.glob(p("content", "events", "*.json")):
        e = load(path)
        start = day(e.get("start"))
        if e.get("status") != "Pending" or not start or (day(e.get("end")) or start) < TODAY:
            continue
        # Visitors write some of these, so keep to one short line of plain characters.
        plain = [" ".join(re.sub(r"[^\w,.'’&:!?()/-]+", " ", text(e.get(k))).split())[:n] for k, n in (("name", 80), ("venue", 50))]
        label = f"{start:%b} {start.day}: " + " · ".join(x for x in plain if x)
        if VISITOR in text(e.get("check")):
            label += " (from a visitor)"
        ticks.append((start, label, {"name": tick_name(path), "label": label, "type": "checkbox", "default": False}))
    return [t[2] for t in sorted(ticks, key=lambda t: t[:2])]


def sync_pickers(sections, towns):
    """Make the choices in .pages.yml match the content: Sections, Town, and the events to approve."""
    import yaml
    path = p(".pages.yml")
    with open(path, encoding="utf-8") as f:
        head, _, body = f.read().partition("\n\n")
    cfg = yaml.safe_load(body)
    choices = {
        "type": pages.EVENT_TYPES,
        "sections": [{"label": s["name"], "value": s["id"]} for s in sections],
        "town": towns,
        "part": [{"label": f'{s["name"]}: {x["name"]}', "value": x["id"]} for s in sections for x in s.get("parts") or []],
    }
    for entry in cfg["content"]:
        if entry["type"] == "collection":
            for f in entry["fields"]:
                if f["name"] in choices:
                    f["options"]["values"] = list(choices[f["name"]])
    events = next(entry for entry in cfg["content"] if entry["name"] == "events")
    events["actions"] = [a for a in events["actions"] if a["name"] != "approve-selected"]
    ticks = pending_ticks()
    if ticks:
        events["actions"].append({**APPROVE_SELECTED, "fields": ticks})
    return write(path, head + "\n\n" + yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True, width=120))


def web_photo(src, out_root):
    """Make a smaller JPEG of an uploaded photo and return its path; None if the photo is missing."""
    from PIL import Image, ImageOps
    rel = src.lstrip("/")
    if not os.path.exists(p(rel)):
        print(f"warning: photo not found: {src}")
        return None
    out_rel = f"images/web/{os.path.splitext(os.path.basename(rel))[0]}.jpg"
    out = os.path.join(out_root, out_rel)
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(p(rel)):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with Image.open(p(rel)) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((1000, 1000))
            im.save(out, "JPEG", quality=80, progressive=True)
    return out_rel


def load_listings(sections, out_root, housekeeping, with_drafts):
    names = {s["id"]: s["name"] for s in sections}
    out = []
    for path in sorted(glob.glob(p("content", "listings", "*.json"))):
        l = load(path)
        tags = l.get("sections") or []
        tags = [tags] if isinstance(tags, str) else tags
        l["section_list"] = ", ".join(n for i, n in names.items() if i in tags)
        if text(l.get("summary")) and not text(l.get("last_updated")):
            l["last_updated"] = TODAY.isoformat()
        l.setdefault("publish", True)   # without it, the switch in Pages CMS could show as off
        draft = l["publish"] is False
        l["status"] = ("Draft: needs your review" if draft else
                       "Live" if any(s["id"] in tags and s.get("publish", True) is not False for s in sections) else
                       "Not live: its section is off")
        if housekeeping:
            save(path, l)
        if draft and not with_drafts:
            continue
        photo = text(l.get("photo"))
        out.append({**l, "sections": tags, "draft": draft,
                    "photo": web_photo(photo, out_root) if photo else None})
    # Featured places first, then by name.
    return sorted(out, key=lambda l: (not l.get("featured"), re.sub(r"^the ", "", l["name"].lower())))


def load_events(towns, housekeeping, with_pending):
    """Upcoming events for the site, soonest first."""
    out = []
    for path in sorted(glob.glob(p("content", "events", "*.json"))):
        e = load(path)
        status, start = e.get("status"), day(e.get("start"))
        end = day(e.get("end")) or start
        if not start:
            problem = "No, it needs a start date"
        elif end < start:
            problem = "No, it ends before it starts"
        elif e.get("town") not in towns:
            problem = "No, it needs a town"
        else:
            problem = ""
        finished = not problem and end < TODAY
        e["on_site"] = "" if status != "Approved" else problem or ("Finished" if finished else "Yes")
        if housekeeping:
            save(path, e)
        if problem or finished or not (status == "Approved" or with_pending and status == "Pending"):
            continue
        out.append({**e, "start": start, "end": end})
    return sorted(out, key=lambda e: (e["start"], e["end"], e["name"]))


def build(out_root, preview):
    live = not preview
    sections = load_sections(live)
    towns = [text(t) for t in load(p("content", "towns.json"))["towns"] if text(t)]
    if live:
        sync_pickers(sections, towns)
    site = {
        "home": load(p("content", "home.json")),
        "towns": towns,
        "annual": load(p("content", "annual.json")),
        "more": load(p("content", "more.json")),
        "sections": [s for s in sections if s.get("publish", True) is not False],
        "listings": load_listings(sections, out_root, live, preview),
        "events": load_events(towns, live, preview),
        "preview": preview,
        "suggest": preview or bool(pages.SUGGEST_URL and pages.TURNSTILE_KEY),
    }
    files = pages.render(site)
    # Remove the page of a section that was unpublished or deleted.
    for path in glob.glob(os.path.join(out_root, "*.html")):
        if os.path.basename(path) not in files:
            with open(path, encoding="utf-8") as f:
                if pages.GENERATED in f.read():
                    os.remove(path)
                    print("removed", os.path.basename(path))
    changed = [name for name, body in files.items() if write(os.path.join(out_root, name), body)]
    print("wrote:", ", ".join(changed) or "nothing, all up to date")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", metavar="FOLDER")
    folder = ap.parse_args().preview
    if folder:
        shutil.copytree(p("assets"), os.path.join(folder, "assets"), dirs_exist_ok=True)
    build(os.path.abspath(folder) if folder else ROOT, bool(folder))
