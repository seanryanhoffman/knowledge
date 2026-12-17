# knowledge

README.md says where everything lives and which script builds each data file. Read only the part you need.

- Done means `bash scripts/check.sh` passes. In CI it also fails when `python build.py`'s output isn't committed, so commit what build.py writes.
- Never hand-edit a file that a script writes (data/beliefs.json, data/time.json, the index.json files, and the outputs README lists for each tools/ script). Change its source and rerun the script, because the next build overwrites hand edits.
- This repository is public. Never write anything in it about Sean's own life, messages, money or calendar, even if a connector shows them to you.
- The `data` branch belongs to the Live data workflow, which force-pushes it every 30 minutes. Don't commit to it.
- The daily and monthly briefings run as scheduled tasks from prompts/ and push straight to main by design.
