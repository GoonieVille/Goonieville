# The service behind "Suggest an event"

A static site can't receive a form, so this small Cloudflare Worker does. It checks each suggestion,
asks Cloudflare Turnstile whether the sender is a robot, and saves the event to `content/events/` as
Pending. It isn't set up yet. Until it is, the live site has no form.

It keeps no names, email addresses or phone numbers: the repository is public, so the form doesn't ask for them.

## Settings

- `TURNSTILE_SECRET` (secret): from the Turnstile widget made for goonieville.com.
- `GITHUB_TOKEN` (secret): a fine-grained token for this repository only, with Contents set to read and write.
- `REPO` and `ORIGINS`: in `wrangler.toml`. Add an address to `ORIGINS` to let another site use the form.

Then put the Worker's address and the Turnstile site key in `SUGGEST_URL` and `TURNSTILE_KEY` in
`scripts/pages.py`. The next build adds the page and the links to it.
