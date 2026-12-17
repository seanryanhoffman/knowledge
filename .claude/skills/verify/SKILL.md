---
name: verify
description: Run the knowledge site from a fresh clone and click through what a change touches, to prove it works beyond scripts/check.sh. Use before calling a change to the site done.
---
1. `bash scripts/check.sh` (data, scripts and JSON).
2. Serve the folder: `python3 -m http.server 8000`, then open http://localhost:8000/ in the browser (a wide window opens on Explore; a phone-sized one opens on Personal).
3. Open the section the change touches and use it the way a visitor would: search with `/`, click a country on the globe, open a Learn subject, open Predictions. Watch the browser console: a new error means it isn't done.
4. Leave config.js's Supabase keys as they are. Chat and accounts stay hidden without them, which is fine for testing; never paste real keys into the repo.
5. For a data change, also run the tools/ script that builds that file (README names it) and check the page that reads it.
