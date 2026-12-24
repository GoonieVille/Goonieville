"""Build goonieville.com from the Pages CMS content.

Inputs (all edited in Pages CMS)
- content/home.json      home page wording and the footer
- content/areas.json     the stretches of coast and their towns (the Town picker's choices)
- content/sections.json  the listing pages (Shopping, Things to do…), in menu order
- content/listings/*.json  one file per shop, hotel or thing to do
- content/events/*.json    one file per event, each Pending, Approved or Rejected

Outputs (never edit these by hand)
- index.html, calendar.html and one page per published section, plus sitemap.xml and robots.txt.
  Only Approved events that haven't finished are on them.
- images/web/  smaller copies of the uploaded photos

Housekeeping it does in content/ and .pages.yml:
- fills the read-only columns: Section(s) and Last updated on listings, On the site on events
- gives a new section or area an id
- keeps the Sections and Town pickers in step with content/sections.json and content/areas.json,
  and the event Type picker with EVENT_TYPES in pages.py

    python scripts/build_site.py                    build the site
    python scripts/build_site.py --preview FOLDER   build a copy in FOLDER that also shows Pending
                                                    events, each tagged, and the "Suggest an
                                                    event" form; changes nothing else
"""
import argparse
import datetime
import glob
import json
import os
import re
import shutil
from zoneinfo import ZoneInfo

import pages

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.datetime.now(ZoneInfo("America/Los_Angeles")).date()
RESERVED_IDS = {"index", "calendar", "suggest-an-event"}   # these pages already exist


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


def text(x):
    return str(x or "").strip()


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"['’]", "", text(s).lower())).strip("-")


def day(v):
    try:
        return datetime.date.fromisoformat(text(v)[:10])
    except ValueError:
        return None


def load_with_ids(name, key, housekeeping):
    """The list in content/<name>.json. New entries get an id, which then never changes."""
    path = p("content", name + ".json")
    cfg = load(path)
    used = set(RESERVED_IDS)
    for item in cfg[key]:
        if not text(item.get("id")) or item["id"] in used:
            base = slugify(item.get("name")) or key
            item["id"], n = base, 2
            while item["id"] in used:
                item["id"], n = f"{base}-{n}", n + 1
        used.add(item["id"])
    if housekeeping:
        save(path, cfg)
    return cfg[key]


def sync_pickers(sections, areas):
    """Make the Sections and Town choices in .pages.yml match the content."""
    import yaml
    path = p(".pages.yml")
    with open(path, encoding="utf-8") as f:
        head, _, body = f.read().partition("\n\n")
    cfg = yaml.safe_load(body)
    choices = {
        "type": pages.EVENT_TYPES,
        "sections": [{"label": s["name"], "value": s["id"]} for s in sections],
        "town": [t for a in areas for t in (a.get("towns") or []) + (a.get("occasional_towns") or [])],
    }
    for entry in cfg["content"]:
        if entry["type"] == "collection":
            for f in entry["fields"]:
                if f["name"] in choices:
                    f["options"]["values"] = list(choices[f["name"]])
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


def load_listings(sections, towns, out_root, housekeeping):
    names = {s["id"]: s["name"] for s in sections}
    out = []
    for path in sorted(glob.glob(p("content", "listings", "*.json"))):
        l = load(path)
        tags = l.get("sections") or []
        tags = [tags] if isinstance(tags, str) else tags
        l["section_list"] = ", ".join(n for i, n in names.items() if i in tags)
        if text(l.get("summary")) and not text(l.get("last_updated")):
            l["last_updated"] = TODAY.isoformat()
        if housekeeping:
            save(path, l)
        photo = text(l.get("photo"))
        out.append({**l, "sections": tags, "area": towns.get(l.get("town")),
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
        area = towns.get(e.get("town"))
        if not start:
            problem = "No, it needs a start date"
        elif end < start:
            problem = "No, it ends before it starts"
        elif not area:
            problem = "No, it needs a town"
        else:
            problem = ""
        finished = not problem and end < TODAY
        e["on_site"] = "" if status != "Approved" else problem or ("Finished" if finished else "Yes")
        if housekeeping:
            save(path, e)
        if problem or finished or not (status == "Approved" or with_pending and status == "Pending"):
            continue
        out.append({**e, "start": start, "end": end, "area": area})
    return sorted(out, key=lambda e: (e["start"], e["end"], e["name"]))


def build(out_root, preview):
    live = not preview
    sections = load_with_ids("sections", "sections", live)
    areas = load_with_ids("areas", "areas", live)
    if live:
        sync_pickers(sections, areas)
    towns = {t: a for a in areas for t in (a.get("towns") or []) + (a.get("occasional_towns") or [])}
    site = {
        "home": load(p("content", "home.json")),
        "areas": areas,
        "sections": [s for s in sections if s.get("publish", True) is not False],
        "listings": load_listings(sections, towns, out_root, live),
        "events": load_events(towns, live, preview),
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
