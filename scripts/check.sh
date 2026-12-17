#!/bin/bash
# The whole check: the Stop hook runs it at the end of cloud sessions (the daily briefing too)
# and CI runs it on every push and PR. Needs only python3 and node; takes a few seconds.
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0

echo "==> build.py: every id and link exists, the numbers obey their relations, daily briefings are valid"
python3 build.py >/tmp/knowledge-build.log 2>&1 || { cat /tmp/knowledge-build.log; fail=1; }

if [ "${CI:-}" = "true" ]; then
  echo "==> build.py's output is committed"
  git diff --stat --exit-code -- data/ || { echo "Run python build.py and commit what it writes."; fail=1; }
fi

echo "==> index.html's scripts exist and parse"
node - index.html <<'JS' || fail=1
// Checks the scripts an HTML page loads: each local <script src> exists, and each one and every
// inline <script> parses. Usage: node - page.html [more.html ...]
const fs = require('fs'), path = require('path'), vm = require('vm'), os = require('os');
const { spawnSync } = require('child_process');
let bad = 0;
const seen = new Set(), classic = [];
function parses(code, name, isModule) {
  if (isModule) {
    const tmp = path.join(os.tmpdir(), `check-${process.pid}-${seen.size}.mjs`);
    fs.writeFileSync(tmp, code);
    const r = spawnSync(process.execPath, ['--check', tmp], { encoding: 'utf8' });
    fs.unlinkSync(tmp);
    if (r.status !== 0) { console.log(`${name}: ${r.stderr.split('\n').slice(1, 5).join(' ')}`); return 1; }
    return 0;
  }
  try { new vm.Script(code, { filename: name }); return 0; }
  catch (e) { console.log(`${name}: ${e.message}`); return 1; }
}
for (const html of process.argv.slice(2)) {
  const src = fs.readFileSync(html, 'utf8');
  const re = /<script\b([^>]*)>([\s\S]*?)<\/script>/gi;
  let m, n = 0;
  while ((m = re.exec(src))) {
    n++;
    const attrs = m[1];
    const isModule = /\btype\s*=\s*["']module["']/i.test(attrs);
    const type = attrs.match(/\btype\s*=\s*["']([^"']+)["']/i);
    if (type && !isModule && !/javascript/i.test(type[1])) continue;   // JSON, templates
    const s = attrs.match(/\bsrc\s*=\s*["']([^"']+)["']/i);
    if (!s) {
      bad |= parses(m[2], `${html} (inline script ${n})`, isModule);
      if (!isModule) classic.push(m[2]);
      continue;
    }
    if (/^(https?:)?\/\//i.test(s[1])) continue;                       // CDN
    const file = path.join(path.dirname(html), s[1].split(/[?#]/)[0]);
    if (!fs.existsSync(file)) { console.log(`${html}: loads ${s[1]}, which doesn't exist`); bad = 1; continue; }
    if (seen.has(file)) continue;
    seen.add(file);
    const code = fs.readFileSync(file, 'utf8');
    bad |= parses(code, file, isModule);
    if (!isModule) classic.push(code);
  }
  // Classic scripts share one global scope, so the same top-level let/const in two files breaks the page.
  if (!bad && classic.length > 1) bad |= parses(classic.join('\n;\n'), `${html} (all its local scripts together)`, false);
  classic.length = 0;
}
process.exit(bad);
JS

echo "==> every .js file parses"
for f in $(git ls-files '*.js'); do node --check "$f" || fail=1; done

echo "==> every JSON file parses"
git ls-files -z '*.json' '*.webmanifest' | python3 -c '
import json, sys
bad = 0
for p in sys.stdin.read().split("\0"):
    if not p:
        continue
    try:
        json.load(open(p, encoding="utf-8"))
    except Exception as e:
        print(f"{p}: {e}")
        bad = 1
sys.exit(bad)' || fail=1

[ "$fail" -eq 0 ] && echo "All checks passed." || echo "Some checks failed."
exit "$fail"
