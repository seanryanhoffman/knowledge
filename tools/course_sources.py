"""Downloads the dictionaries and texts behind the full language courses and turns them into tools/cache/, which
tools/build_courses.py uses to check the units and to find examples, glosses and forms. Only needed to change a course.
  pip install wordfreq                      (word frequencies of Spanish)
  python tools/course_sources.py            all three languages: 3 GB of downloads, a few minutes
  python tools/course_sources.py la         only Latin
Writes, per language: <l>_f.pkl every form and the words it can belong to, <l>_g.pkl meanings, <l>_t.pkl tables of forms,
<l>_r.pkl how often each word occurs, and <l>_x.pkl sentence pairs (Spanish and Latin).
Sources: Wiktionary through kaikki.org (CC BY-SA 4.0), Tatoeba (CC BY 2.0 FR), wordfreq (Spanish frequencies),
The Latin Library through CLTK (classical authors only are counted), Perseus canonical-greekLit (CC BY-SA 4.0)."""
import bz2, glob, io, json, os, pickle, re, sys, tarfile, unicodedata, urllib.request
from collections import Counter, defaultdict
from multiprocessing import Pool

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache')
SRC = os.environ.get('COURSE_SRC') or os.path.join(CACHE, 'src'); OUT = os.environ.get('COURSE_OUT') or CACHE
K = 'https://kaikki.org/dictionary/'; T = 'https://downloads.tatoeba.org/exports/'; G = 'https://codeload.github.com/'
FILES = {
    'es': {'es.jsonl': K + 'Spanish/kaikki.org-dictionary-Spanish.jsonl', 'spa.tsv.bz2': T + 'per_language/spa/spa_sentences_detailed.tsv.bz2', 'spa-eng.bz2': T + 'per_language/spa/spa-eng_links.tsv.bz2'},
    'la': {'la.jsonl': K + 'Latin/kaikki.org-dictionary-Latin.jsonl', 'lat.tsv.bz2': T + 'per_language/lat/lat_sentences_detailed.tsv.bz2', 'lat-eng.bz2': T + 'per_language/lat/lat-eng_links.tsv.bz2', 'll.tgz': G + 'cltk/lat_text_latin_library/tar.gz/refs/heads/master'},
    'grc': {'grc.jsonl': K + 'Ancient%20Greek/kaikki.org-dictionary-AncientGreek.jsonl', 'grk.tgz': G + 'PerseusDL/canonical-greekLit/tar.gz/refs/heads/master'}}
PAIRS = {'eng.tsv.bz2': T + 'per_language/eng/eng_sentences_detailed.tsv.bz2', 'ul.tar.bz2': T + 'user_languages.tar.bz2'}
ROMANS = r'caesar|cicero|livy.liv\.\d|vergil|ovid|sall|tac|nepos|phaedr|pliny|sen|suet|catull|hor|martial|quintilian.quintilian\.inst|petron|varro|curtius|prop|tib|lucretius|lucan|juvenal|ter\.|plautus|valmax|frontinus|vitr|columella|celsus|cato.cato'
GREEKS = 'tlg0059 tlg0032 tlg0003 tlg0540 tlg0014 tlg0010 tlg0011 tlg0006 tlg0019 tlg0085 tlg0086 tlg0026 tlg0028 tlg0027'.split()
NOT = {'name', 'character', 'suffix', 'prefix', 'symbol', 'phrase', 'proverb', 'abbrev', 'letter', 'contraction', 'infix', 'punct', 'affix', 'interfix', 'combining_form', 'romanization'}
OLD = {'es': {'obsolete', 'archaic', 'rare', 'dated', 'historical', 'misspelling', 'abbreviation'}, 'la': {'obsolete', 'archaic', 'rare', 'Medieval', 'New-Latin', 'misspelling', 'Medieval-Latin'},
       'grc': {'Medieval', 'Modern', 'Hellenistic', 'Tragic-Ancient-Greek', 'poetic', 'Epic', 'Ionic', 'Doric', 'Koine', 'Byzantine', 'Aeolic', 'obsolete', 'rare', 'Homeric'}}
P = lambda f: os.path.join(SRC, f)


def save(x, f):
    with open(os.path.join(OUT, f), 'wb') as h: pickle.dump(x, h, 4)


def get(L):
    os.makedirs(SRC, exist_ok=True)
    for f, u in {**FILES[L], **(PAIRS if L != 'grc' else {})}.items():
        if os.path.exists(P(f)): continue
        print('downloading', u, flush=True); urllib.request.urlretrieve(u, P(f) + '.part'); os.replace(P(f) + '.part', P(f))


def without(s, marks): return unicodedata.normalize('NFC', ''.join(c for c in unicodedata.normalize('NFD', s) if c not in marks))


def plain(s, L):
    """how a form is looked up: Spanish as written, Latin without marks and with i and u, Greek without length marks and with acutes for graves"""
    if L == 'es': return s.lower()
    if L == 'grc': return without(''.join('\u0301' if c == '\u0300' else c for c in unicodedata.normalize('NFD', s.lower())), '\u0304\u0306')
    s = ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if not unicodedata.combining(c))
    return s.replace('j', 'i').replace('v', 'u').replace('æ', 'ae').replace('œ', 'oe')


def head(s, L): return without(s, '\u0304\u0306') if L == 'grc' else without(s, '\u0304\u0306\u0308\u0361') if L == 'la' else s


def part(a):
    """one slice of the dictionary: the words with their meanings and tables, and every form that points to a word"""
    L, i, j = a; words = []; F = set(); f = open(P(L + '.jsonl'), 'rb'); f.seek(i)
    if i: f.readline()
    while f.tell() <= j:
        l = f.readline()
        if not l: break
        d = json.loads(l); w = d.get('word'); p = d.get('pos'); real = []; tab = []; mac = []; tt = ''
        if not w: continue
        for s in d.get('senses', []):
            to = s.get('form_of') or s.get('alt_of')
            if to: F |= {(plain(w, L), head(x['word'], L), p) for x in to if x.get('word')}
            else: real.append((s.get('tags', []), (s.get('glosses') or [''])[-1]))
        if not real: continue
        for x in d.get('forms', []):
            t = x.get('tags', []); g = x.get('form') or ''
            if L == 'la' and 'canonical' in t: mac.append(g)
            if 'table-tags' in t: tt = g; continue
            if {'inflection-template', 'class', 'romanization'} & set(t) or g in ('', '-', '—') or ' ' in g: continue
            if L != 'grc': F.add((plain(g, L), w, p)); tab.append((' '.join(sorted(t)), g)); continue
            if re.search('[A-Za-z]', g): continue
            for h in ([g.replace('(ν)', ''), g.replace('(ν)', 'ν')] if '(ν)' in g else [g]):
                h = head(h, L); tab.append((head(tt, L), ' '.join(sorted(t)), h))
                if 'Attic' in tt or not re.search('Epic|Ionic|Doric|Koine|Aeolic|Tragic|Arcado|Boeotian|Cretan|Byzantine|Laconian|Locrian|Elean', tt): F.add((plain(h, L), head(w, L), p))
        if L == 'la': mac += re.findall(r'[A-Za-zāēīōūȳĀĒĪŌŪȲ]+', ((d.get('head_templates') or [{}])[0].get('expansion') or ''))
        words.append((head(w, L) if L == 'grc' else w, p, real[:6], tab if p in ('verb', 'noun', 'adj', 'pron', 'det', 'num', 'article') or L == 'grc' else [], mac))
    return words, F


def dictionary(L):
    n = os.path.getsize(P(L + '.jsonl')); c = max(2, os.cpu_count() or 2)
    with Pool(c) as pool: got = pool.map(part, [(L, n * x // c, n * (x + 1) // c - 1) for x in range(c)])
    by = defaultdict(list); forms = defaultdict(set); mac = defaultdict(set); tabs = {}
    for words, F in got:
        for w, p, real, tab, m in words:
            by[w].append((p, real)); forms[plain(w, L)].add((w, p))
            if L == 'la':
                for x in m + [g for _, g in tab]: mac[plain(x, L)].add(without(x, '\u0306\u0361').lower())
            if tab and (w, p) not in tabs:
                if L == 'grc': tabs[w, p] = tab
                else:
                    d = tabs[w, p] = {}
                    for t, g in tab:
                        if g not in d.setdefault(t, []): d[t].append(g)
        for a, w, p in F: forms[a].add((w, p))
    save((dict(forms), dict(mac)), L + '_f.pkl'); save(tabs, L + '_t.pkl')
    save({(w, p): [g for _, g in real][:2] for w, x in by.items() for p, real in reversed(x)}, L + '_g.pkl')
    print(L, len(by), 'words,', len(forms), 'forms', flush=True); return by, forms


def tei(t):
    t = re.sub(r'(?s)<teiHeader.*?</teiHeader>|<note.*?</note>|<speaker>.*?</speaker>|<label>.*?</label>|<head>.*?</head>', ' ', t)
    return re.sub(r'<[^>]+>', ' ', re.sub(r'-\s*<lb[^>]*/>\s*', '', t))


def counts(L):
    """how often every form occurs"""
    if L == 'es':
        import wordfreq
        return {f: wordfreq.word_frequency(f, 'es') for f in wordfreq.top_n_list('es', 60000) if re.match(r'^[a-záéíóúüñ]+$', f)}
    C = Counter(); seen = {}
    with tarfile.open(P('ll.tgz' if L == 'la' else 'grk.tgz')) as z:
        for m in z:
            b = m.name.rsplit('/', 1)[-1].split('.')
            if L == 'la' and re.search(r'/(' + ROMANS + r')[^/]*(/|\.txt$)', m.name.lower()) and m.name.endswith('.txt'):
                C.update(re.findall('[a-z]+', plain(z.extractfile(m).read().decode('utf-8', 'ignore'), L)))
            if L == 'grc' and b[0] in GREEKS and m.name.endswith('.xml') and 'grc' in m.name: seen[b[0], b[1]] = tei(z.extractfile(m).read().decode('utf-8', 'ignore'))
    for (a, _), t in seen.items():
        for x in re.findall(r"[\u0370-\u03ff\u1f00-\u1fff\u0300-\u036f]+[’'᾽ʼ]?", unicodedata.normalize('NFC', t[:600000] if a == 'tlg0086' else t)):
            d = unicodedata.normalize('NFD', plain(x, L)); at = [i for i, c in enumerate(d) if c in '\u0301\u0342']   # the second accent before an enclitic goes
            x = unicodedata.normalize('NFC', d[:at[1]] + d[at[1] + 1:] if len(at) > 1 else d); y = x.rstrip("’'᾽ʼ")
            from build_courses import ELIDED
            C[plain(ELIDED.get(y, y), L) if y != x else y] += 1
    return {f: c for f, c in C.items() if c > 1}


def ranks(L, by, forms):
    """a form that can belong to several words counts for each in proportion to how common the word is otherwise"""
    C = counts(L); old = OLD[L]; cand = {}
    fine = {(w, p) for w, x in by.items() for p, real in x if p not in NOT and any('Attic' in t or not old & set(t) for t, _ in real)}
    for f in C:
        s = {k for k in forms.get(f, ()) if k in fine}
        if not s and L == 'la': s = next((s for e in ('que', 'ne', 'ue') if f.endswith(e) and len(f) > len(e) + 1 and (s := {k for k in forms.get(f[:-len(e)], ()) if k in fine})), None)
        if s: cand[f] = s
    S = defaultdict(float)
    for f, s in cand.items():
        for k in s: S[k] += C[f] / len(s)
    for _ in range(8):
        N = defaultdict(float)
        for f, s in cand.items():
            z = sum(S[k] for k in s)
            for k in s: N[k] += C[f] * S[k] / z
        S = N
    R = defaultdict(float)
    for (w, _), v in S.items(): R[plain(w, L)] += v
    save(dict(R), L + '_r.pkl'); print(L, 'most common:', ' '.join(sorted(R, key=lambda w: -R[w])[:12]), flush=True)


def pairs(L):
    """Tatoeba sentences with their English translation, only by people who know the language well"""
    code, need = {'es': ('spa', {'5'}), 'la': ('lat', {'4', '5'})}[L]; level = {}; S = {}; E = {}; en = {}
    with tarfile.open(P('ul.tar.bz2')) as z:
        for l in io.TextIOWrapper(z.extractfile('user_languages.csv'), encoding='utf-8'):
            p = l.split('\t')
            if len(p) > 2 and p[0] == code: level[p[2]] = p[1]
    for l in bz2.open(P(code + '.tsv.bz2'), 'rt', encoding='utf-8'):
        p = l.rstrip('\n').split('\t')
        if level.get(p[3]) in need and len(p[2]) < 90: S[p[0]] = (p[2], level[p[3]])
    for l in bz2.open(P(code + '-eng.bz2'), 'rt'):
        a, b = l.split()[:2]
        if a in S: E.setdefault(a, []).append(b)
    want = {b for v in E.values() for b in v[:4]}
    for l in bz2.open(P('eng.tsv.bz2'), 'rt', encoding='utf-8'):
        p = l.rstrip('\n').split('\t', 4)
        if p[0] in want: en[p[0]] = p[2]
    out = [(S[a][0], c[0], int(a), S[a][1]) for a, v in E.items() if (c := [en[b] for b in v[:4] if b in en])]
    save(out, L + '_x.pkl'); print(L, len(out), 'sentence pairs', flush=True)


if __name__ == '__main__':
    for L in [a for a in sys.argv[1:] if a in FILES] or FILES:
        get(L); ranks(L, *dictionary(L))
        if L != 'grc': pairs(L)
