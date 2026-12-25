"""Change event statuses for the Approve and Reject buttons in Pages CMS.

Run by .github/workflows/event-status.yml. What Pages CMS sent is read from GitHub's event file and
never put in the workflow's env, because it holds the email address of whoever pressed the button and
the logs are public. Nothing in it is trusted: the button must be one listed here, and the event must
be an existing file in content/events/.
"""
import json
import os

import build_site as site


def set_status(path, status):
    e = site.load(path)
    if e.get("status") != status:
        e["status"] = status
        site.save(path, e)
        print(f"{status}: {os.path.basename(path)}")


def main(payload):
    button = payload["action"]["name"]
    folder = site.p("content", "events")
    names = sorted(n for n in os.listdir(folder) if n.endswith(".json"))
    if button in ("approve", "reject"):
        wanted = payload["context"]["path"]
        name = next((n for n in names if f"content/events/{n}" == wanted), None)
        if not name:
            raise SystemExit("That event isn't in content/events.")
        set_status(os.path.join(folder, name), "Approved" if button == "approve" else "Rejected")
    elif button == "approve-selected":
        ticks = payload.get("inputs") or {}
        for name in names:
            path = os.path.join(folder, name)
            # An event that was rejected or approved since the window was opened is left alone.
            if ticks.get(site.tick_name(path)) in (True, "true") and site.load(path).get("status") == "Pending":
                set_status(path, "Approved")
    else:
        raise SystemExit("Unknown button.")


if __name__ == "__main__":
    main(json.loads(site.load(os.environ["GITHUB_EVENT_PATH"])["inputs"]["payload"]))
