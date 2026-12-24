#!/bin/bash
# Build the pages and save them to main, for the GitHub Actions. Any arguments are a command to run
# before the build. A save in Pages CMS can land while this runs, which makes GitHub refuse the push,
# so it then starts again from the newest content.
set -e
git config user.name "cms-bot"
git config user.email "cms-bot@users.noreply.github.com"
for try in 1 2 3 4 5 6 7 8; do
  git fetch origin main
  git reset --hard FETCH_HEAD
  "$@"
  python scripts/build_site.py
  git add -A
  git diff --cached --quiet && exit 0
  git commit -m "Rebuild site from Pages CMS content"
  git push origin HEAD:main && exit 0
  sleep $((try + RANDOM % 4))
done
echo "::error::The pages could not be saved after 8 tries."
exit 1
