# The service behind "Suggest an event"

A static site can't receive a form, so this small Cloudflare Worker does. It checks each suggestion,
asks Cloudflare Turnstile whether the sender is a robot, and saves the event to `content/events/` in the
shared database as Pending. It runs as `goonieville-suggest` in David's Cloudflare account, which deploys this folder
whenever main changes.

The page's script (`assets/suggest.js`) sends the form as JSON. If that script doesn't run, the browser sends the
form itself, and the Worker answers with a small page instead.

It keeps no names, email addresses or phone numbers: approved events are public, so the form doesn't ask for them.

## Settings

- `TURNSTILE_SECRET` (secret): from the Turnstile widget made for goonieville.com.
- `GITHUB_TOKEN` (secret): a fine-grained token for the shared database only, with Contents set to read and write.
- `REPO` and `ORIGINS`: in `wrangler.toml`. Add an address to `ORIGINS` to let another site use the form.

The Worker's address and the Turnstile site key are in `scripts/pages.py`, as `SUGGEST_URL` and
`TURNSTILE_KEY`. Empty either one to take the form off the site.

The GitHub token was made in December 2026 to last 366 days. When it runs out the form stops saving,
so make a new one and replace the secret before then.
