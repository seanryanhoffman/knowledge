"""Builds the full language courses of Learn (Spanish, Latin) from tools/courses/ (format: tools/courses/HOW.txt).
  python tools/build_courses.py                     decks data/learn/decks/<lang>-NN.json and data/learn/langs.json
  python tools/build_courses.py la grc              only these languages
  python tools/build_courses.py --check es 07 [08]  only checks these units against the dictionary (needs tools/cache)
With the dictionaries in tools/cache (python tools/course_sources.py) it first refreshes tools/courses/<lang>.data.json:
an example sentence for each word, the meaning of each word in the readings, and the forms the trainer asks.
Without them it builds from the saved copy, so nothing has to be downloaded to change a lesson.
"""
import json, os, pickle, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
SRC, CACHE = os.path.join(HERE, 'courses'), os.path.join(HERE, 'cache')
OUT = os.path.join(HERE, '..', 'data', 'learn')
LANGS = ['es', 'la', 'grc']
errs = []
R = lambda *p: open(os.path.join(*p), encoding='utf-8')
WORD = re.compile(r"[^\W\d_]+(?:[\u0300-\u036f][^\W\d_]*)*[’᾽]?")
nomarks = lambda s: ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c))
low = lambda s: unicodedata.normalize('NFC', s).lower()


def bare(s, L):
    """the form a word is looked up by: Latin without macrons, u for v; Greek with a grave written as an acute, no long marks, one accent"""
    if L == 'grc':
        d = ''.join('\u0301' if c == '\u0300' else c for c in unicodedata.normalize('NFD', s.lower()) if c not in '\u0304\u0306')
        at = [i for i, c in enumerate(d) if c in '\u0301\u0342']
        return unicodedata.normalize('NFC', d[:at[1]] + d[at[1] + 1:] if len(at) > 1 else d)
    return low(s) if L == 'es' else nomarks(s.lower()).replace('j', 'i').replace('v', 'u').replace('æ', 'ae').replace('œ', 'oe')


# ---------- the forms the trainer asks: what a set is called -> the tags of the dictionary's tables ----------
P3 = [('yo', 'first-person singular'), ('tú', 'second-person singular'), ('usted, él, ella', 'singular third-person'),
      ('nosotros', 'first-person plural'), ('ustedes, ellos', 'plural third-person')]
L6 = [('I', 'first-person singular'), ('you, one', 'second-person singular'), ('he, she, it', 'singular third-person'),
      ('we', 'first-person plural'), ('you, several', 'plural second-person'), ('they', 'plural third-person')]
ES = {'present': 'indicative present', 'preterite': 'indicative preterite', 'imperfect': 'imperfect indicative', 'future': 'future indicative', 'conditional': 'conditional indicative',
      'present subjunctive': 'present subjunctive', 'imperfect subjunctive': 'imperfect subjunctive'}
LA = {'present': 'active indicative present', 'imperfect': 'active imperfect indicative', 'future': 'active future indicative', 'perfect': 'active indicative perfect',
      'pluperfect': 'active indicative pluperfect', 'future perfect': 'active future indicative perfect', 'passive present': 'indicative passive present', 'passive imperfect': 'imperfect indicative passive',
      'passive future': 'future indicative passive', 'present subjunctive': 'active present subjunctive', 'imperfect subjunctive': 'active imperfect subjunctive',
      'perfect subjunctive': 'active perfect subjunctive', 'pluperfect subjunctive': 'active pluperfect subjunctive', 'passive present subjunctive': 'passive present subjunctive',
      'passive imperfect subjunctive': 'imperfect passive subjunctive'}
CASES = [(f'{c} {n}', f'{n} {c}' if n + c < c + n else f'{c} {n}') for n in ('singular', 'plural') for c in ('nominative', 'genitive', 'dative', 'accusative', 'ablative', 'vocative')]
MISC = {('es', 'participles'): [('past participle (hecho)', 'participle past'), ('gerund (haciendo)', 'gerund')],
        ('es', 'commands'): [('tú', 'imperative second-person singular'), ('tú, with no', 'imperative negative second-person singular'), ('usted', 'imperative singular third-person'), ('ustedes', 'imperative plural third-person')],
        ('la', 'imperatives'): [('to one', 'active imperative present second-person singular'), ('to several', 'active imperative plural present second-person')],
        ('la', 'infinitives'): [('present active', 'active infinitive present'), ('perfect active', 'active infinitive perfect'), ('present passive', 'infinitive passive present')],
        ('la', 'participles'): [('present', 'active participle present'), ('perfect passive', 'participle passive perfect'), ('future active', 'active future participle'), ('gerundive', 'future participle passive')]}
GRC = {}          # Greek: a set is one of the dictionary's tables and the tags in it; the middle and passive share forms outside the future and aorist
for t in ('present', 'imperfect', 'future', 'aorist', 'perfect'):
    GRC[t] = (t, ['active indicative']); GRC['middle ' + t] = (t, ['indicative middle passive', 'indicative middle'])
for t in ('future', 'aorist'): GRC['passive ' + t] = (t, ['indicative passive'])
for t in ('present', 'aorist'):
    for m in ('subjunctive', 'optative'): GRC[f'{t} {m}'] = (t, ['active ' + m]); GRC[f'middle {t} {m}'] = (t, [f'middle {m} passive' if m < 'p' and False else ' '.join(sorted(['middle', 'passive', m])), 'middle ' + m])
G6 = [('I', 'first-person singular'), ('you, one', 'second-person singular'), ('he, she, it', 'singular third-person'), ('we', 'first-person plural'), ('you, several', 'plural second-person'), ('they', 'plural third-person')]
GM = {'imperatives': [('to one, present', 'present', 'active imperative second-person singular'), ('to several, present', 'present', 'active imperative plural second-person'), ('to one, aorist', 'aorist', 'active imperative second-person singular'), ('to several, aorist', 'aorist', 'active imperative plural second-person')],
      'infinitives': [('present active', 'present', 'active infinitive'), ('aorist active', 'aorist', 'active infinitive'), ('present middle, passive', 'present', 'infinitive middle passive'), ('future active', 'future', 'active infinitive'), ('aorist passive', 'aorist', 'infinitive passive')],
      'participles': [(f'{t} {v}, {g}', t, ' '.join(sorted(x.split() + [g, 'participle']))) for t, v, x in (('present', 'active', 'active'), ('aorist', 'active', 'active'), ('present', 'middle', 'middle passive'), ('aorist', 'passive', 'passive')) for g in ('masculine', 'feminine', 'neuter')]}
GC = [(f'{c} {n}', ' '.join(sorted((c, n)))) for n in ('singular', 'plural') for c in ('nominative', 'genitive', 'dative', 'accusative')]
SETS = {'grc': set(GRC) | set(GM) | {'cases'}, 'es': set(ES) | {'commands', 'participles'}, 'la': set(LA) | {'cases', 'imperatives', 'infinitives', 'participles'}}
DROP = {'informal', 'formal', 'second-person-semantically'}
OFF = {'vos-form', 'imperfect-se', 'dialectal', 'archaic', 'obsolete', 'rare', 'alternative', 'poetic', 'sigmatic', 'potential', 'aorist', 'negative'}


class Dic:
    def __init__(s, L):
        g = lambda x: pickle.load(open(os.path.join(CACHE, f'{L}_{x}.pkl'), 'rb'))
        s.L = L; s.f, s.mac = g('f'); s.g = g('g'); s._t = None; s.load = g; s.pos = {}
    @property
    def t(s):
        if s._t is None: s._t = s.load('t')
        return s._t

    def problem(s, w, marks=True):
        b = bare(w, s.L)
        if s.L == 'grc':
            if b[-1] in '’᾽': return None if len(b) < 9 else f'elided: {w}'
            for x in (b, b.replace('ττ', 'σσ'), b.rstrip('ν'), b + 'ν'):
                if x in s.f: return None
            near = s.plain.get(nomarks(b))
            return f'not in the dictionary: {w}' + (f' (did you mean {", ".join(sorted(near)[:4])}?)' if near else '')
        if s.L == 'es':
            if b in s.f or re.sub(r'(me|te|se|nos|los?|las?|les?|os)$', '', re.sub(r'(me|te|se|nos)(lo|la|los|las)$', '', b)) in s.f: return None
            if re.sub(r'(me|te|se|nos|los?|las?|les?|os)+$', '', nomarks(b)) and nomarks(re.sub(r'((me|te|se|nos)?(los?|las?|les?)|me|te|se|nos|os)$', '', b)) in s.plain: return None
            near = s.plain.get(nomarks(b))
            return f'not in the dictionary: {w}' + (f' (did you mean {", ".join(sorted(near)[:3])}?)' if near else '')
        for enc in ('', 'que', 'ne', 'ue', 'cum'):
            if enc and not (b.endswith(enc) and len(b) > len(enc) + 1): continue
            c = b[:-len(enc)] if enc else b; v = low(w)[:-len(enc)] if enc else low(w)
            if c in s.f or c in s.mac:
                m = s.mac.get(c)
                if not marks or not m or v.replace('j', 'i') in m: return None
                if enc and any(x.replace('ā', 'a') == v.replace('ā', 'a') for x in m): return None
                return f'macrons of {w}: the dictionary has {", ".join(sorted(m)[:4])}'
        return f'not in the dictionary: {w}'
    @property
    def plain(s):
        if not hasattr(s, '_p'):
            s._p = {}
            for w in s.f: s._p.setdefault(nomarks(w), set()).add(w)
        return s._p

    def table(s, w, pos):
        return next((s.t[w, q] for q in sorted(pos, key=lambda q: q != s.pos.get(w)) if (w, q) in s.t), None)

    def ask(s, st, w):
        """the forms of one word in one set: [[who, [right answers]]]"""
        if s.L == 'grc': return s.greek(st, w)
        T = {}
        t = s.table(w, ('verb',) if st != 'cases' else ('noun', 'adj', 'pron', 'det', 'num'))
        if not t: return None
        for k, v in t.items():
            tags = set(k.split()) - DROP
            for x in v:
                T.setdefault(' '.join(sorted(tags)), []).append(x)
        get = lambda tg: list(dict.fromkeys(x for x in T.get(' '.join(sorted(tg.split())), []) if x not in ('-', '—')))
        if (s.L, st) in MISC: ask = MISC[s.L, st]
        elif st == 'cases': ask = CASES
        else: base = (ES if s.L == 'es' else LA)[st]; ask = [(n, base + ' ' + t) for n, t in (P3 if s.L == 'es' else L6)]
        out = [[n, get(tg)] for n, tg in ask]
        if st == 'cases':                   # adjectives and pronouns: the masculine, which some tables give together with other genders
            G = {'masculine', 'feminine', 'neuter'}
            for x, (n, tg) in zip(out, ask):
                if not x[1]: x[1] = next((get(k) for k in sorted(T, key=len) if 'masculine' in k and set(k.split()) - G == set(tg.split())), [])
            def tidy(v):
                v = [unicodedata.normalize('NFC', re.sub('i\u0304[\u0306](?=us$)', 'i\u0304', unicodedata.normalize('NFD', x))) for x in v if 'j' not in x and '\u0361' not in unicodedata.normalize('NFD', x)]
                v = [unicodedata.normalize('NFC', re.sub('\u0304\u0306', '', unicodedata.normalize('NFD', x))) for x in v]
                return sorted(dict.fromkeys(v), key=lambda x: x.endswith('īs') and any(y.endswith('ēs') for y in v))
            if s.L == 'la': out = [[n, tidy(v)] for n, v in out]
        return [x for x in out if x[1]]

    def greek(s, st, w):
        t = next((s.t[w, q] for q in (('verb',) if st != 'cases' else ('noun', 'adj', 'pron', 'det', 'num')) if (w, q) in s.t), None)
        if not t:
            q = s.greek(st, w.replace('ττ', 'σσ')) if 'ττ' in w else None      # the dictionary has πράσσω for Attic πράττω
            return q and [[n, [x.replace('σσ', 'ττ') for x in A]] for n, A in q]
        def get(tense, tags):          # the Attic, then the contracted, then the plain table
            for n in ('Attic contracted ', 'contracted ', 'Attic ', ''):
                r = list(dict.fromkeys(f for a, b, f in t if a == n + tense and b == tags and 'εσκ' not in f))
                if r: return r
            return []
        if st in GM: return [x for x in ([n, get(a, b)] for n, a, b in GM[st]) if x[1]]
        if st == 'cases':
            T = next((a for a, _, _ in t if a.startswith('Attic') and 'decl' in a), next((a for a, _, _ in t if 'decl' in a), ''))
            f = lambda g: [x for x in ([n, list(dict.fromkeys(f for a, b, f in t if a == T and b == ' '.join(sorted(b0.split() + g))))] for n, b0 in GC) if x[1]]
            return f([]) or f(['masculine']) or f(['feminine', 'masculine'])
        a, B = GRC[st]
        for b in B:
            r = [x for x in ([n, get(a, ' '.join(sorted((b + ' ' + x).split())))] for n, x in G6) if x[1]]
            if r: return r
        return None


# ---------- reading the sources ----------
def header(L):
    h = {}
    for l in R(SRC, L + '.txt'):
        l = l.strip()
        if not l or l[0] == '#': continue
        k, _, v = l.partition(':'); v = v.strip()
        if k == 'level': h.setdefault('levels', []).append([x.strip() for x in v.split('|')])
        elif k in ('about', 'more'): h.setdefault(k, []).append([x.strip() for x in v.split('|', 2)])
        else: h[k] = v
    return h


def wordlist(L):
    out = []; seen = {}
    for n, l in enumerate(R(SRC, L + '.words.txt'), 1):
        l = l.strip()
        if not l or l[0] == '#': continue
        p = [x.strip() for x in l.split('|', 3)]
        if len(p) != 4 or not all(p): errs.append(f'{L}.words.txt line {n}: needs word | part of speech | shown as | meaning'); continue
        if p[0] in seen: errs.append(f'{L}.words.txt line {n}: {p[0]} is also on line {seen[p[0]]}'); continue
        seen[p[0]] = n; out.append({'w': p[0], 'p': p[1], 'd': p[2], 'g': p[3]})
    return out


def unit(L, nn):
    U = {'nn': nn, 'words': [], 'sum': [], 'd': [], 'f': [], 'read': None, 'q': [], 'ok': set()}; name = f'{L}/{nn}.txt'
    bad = lambda n, m: errs.append(f'{name} line {n}: {m}')
    for n, l in enumerate(R(SRC, L, nn + '.txt'), 1):
        l = unicodedata.normalize('NFC', l.strip())
        if not l or l[0] == '#': continue
        if l.startswith('- '):
            p = [x.strip() for x in l[2:].split('|', 1)]
            if len(p) != 2 or not all(p): bad(n, 'a section needs heading | explanation'); continue
            if p[1].count('*') % 2: bad(n, 'a star without its pair')
            U['sum'].append([p[0], p[1], []]); continue
        if l.startswith('> '):
            p = [x.strip() for x in l[2:].split('||')]
            if len(p) != 2 or not all(p) or not U['read']: bad(n, 'a reading line needs > foreign || English, after read:'); continue
            U['read']['p'].append(p); continue
        k, _, v = l.partition(':'); v = v.strip(); p = [x.strip() for x in v.split('|')]
        if k in ('name', 'goal', 'talk'): U[k] = v
        elif k == 'words': U['words'] += [x.strip() for x in v.split(',') if x.strip()]
        elif k == 'ok': U['ok'] |= {x.strip() for x in re.split(r'[,\s]+', v) if x.strip()}
        elif k == 't':
            if not U['sum']: bad(n, 'a table row before any heading'); continue
            T = U['sum'][-1][2]
            if T and len(T[0]) != len(p): bad(n, f'{len(p)} cells, but the table has {len(T[0])} columns')
            T.append(p)
        elif k == 'd':
            if len(p) != 3 or not p[0] or not p[1]: bad(n, 'a drill needs question | answer | note'); continue
            gap = p[0].count('___')
            if gap > 1: bad(n, 'more than one gap')
            if gap and '(' not in p[0]: bad(n, 'a gap needs a cue in brackets')
            U['d'].append({'q': p[0], 'a': [x.strip() for x in p[1].split(' / ')], 'x': '' if p[2] == '-' else p[2], 'gap': gap})
        elif k == 'f':
            st, _, ws = v.partition(':'); st = st.strip()
            if st not in SETS[L]: bad(n, f'no form set "{st}"'); continue
            U['f'].append([st, [x.strip() for x in ws.split(',') if x.strip()]])
        elif k == 'read': U['read'] = {'t': v, 'p': []}
        elif k == 'src' and U['read']: U['read']['src'] = v
        elif k == 'q':
            w = [x.strip() for x in p[2].split(' / ')] if len(p) == 3 else []
            if len(p) != 3 or len(w) != 3: bad(n, 'a question needs question | right | wrong / wrong / wrong'); continue
            if p[1] in w: bad(n, 'the right answer is also a wrong one')
            U['q'].append({'q': p[0], 'a': p[1], 'w': w})
        else: bad(n, f'not understood: {l[:50]}')
    for k in ('name', 'goal', 'talk'):
        if not U.get(k): errs.append(f'{name}: needs {k}:')
    if not 4 <= len(U['sum']) <= 9: errs.append(f'{name}: {len(U["sum"])} sections')
    if len(U['d']) < 12: errs.append(f'{name}: only {len(U["d"])} drills')
    if not U['read'] or len(U['read']['p']) < 4: errs.append(f'{name}: needs a reading')
    if len(U['q']) < 4: errs.append(f'{name}: only {len(U["q"])} questions')
    qs = [x['q'] for x in U['d']]
    for x in {x for x in qs if qs.count(x) > 1}: errs.append(f'{name}: the same drill twice: {x}')
    return U


def speaker(t):
    m = re.match(r'^([^\s:]+(?: [^\s:]+)?): ', t)
    return (m.group(1), t[m.end():]) if m else ('', t)


def check(L, U, D, known=None):
    """every word of the language in the unit against the dictionary"""
    name = f'{L}/{U["nn"]}.txt'; ok = {bare(x, L) for x in U['ok']}; said = set(); real = bool(U['read'] and U['read'].get('src'))
    def words(t, where, marks=True):
        for w in WORD.findall(t):
            if bare(w, L) in ok or len(w) < 2 or (w, where) in said: continue
            m = D.problem(w, marks)
            if m: said.add((w, where)); errs.append(f'{name} {where}: {m}')
    for h, t, T in U['sum']:
        for x in re.findall(r'\*([^*]+)\*', t): words(re.sub(r'(^|\s)-[^\s,.]+|[^\s,.]+-(?=$|[\s,.])', ' ', x), f'"{h}"', L == 'la')
    for d in U['d']:
        for a in d['a']: words(a, f'drill "{d["q"][:30]}"')
        if d['gap']: words(re.sub(r'\([^)]*\)', '', d['q']), f'drill "{d["q"][:30]}"')
    if U['read']:
        for a, _ in U['read']['p']: words(speaker(a)[1], 'reading', not real)
    for st, ws in U['f']:
        for w in ws:
            if not D.ask(st, w if L != 'la' else lemma(D, w)): errs.append(f'{name}: no {st} forms for {w}')
    if known is not None:
        for w in U['words']:
            if bare(w, L) not in known: errs.append(f'{name}: {w} is not in the word list')


def lemma(D, w):
    b = bare(w, D.L)
    if not hasattr(D, 'lem'):
        D.lem = {}
        for (x, p) in D.t: D.lem.setdefault(bare(x, D.L), []).append(x)
    L = D.lem.get(b, [w]); return L[0]


if __name__ == '__main__' and sys.argv[1:2] == ['--check']:
    L = sys.argv[2]; D = Dic(L); f = os.path.join(SRC, L + '.words.txt')
    known = {bare(x['w'], L) for x in wordlist(L)} if os.path.exists(f) else None
    for nn in sys.argv[3:]:
        U = unit(L, nn); check(L, U, D, known); r = U['read'] or {'p': []}
        print(f'{L}/{nn}: {len(U["sum"])} sections, {len(U["d"])} drills, {sum(len(WORD.findall(a)) for a, _ in r["p"])} words read, {len(U["q"])} questions')
    print('\n'.join(errs) or 'No problems.'); sys.exit(bool(errs))


ELIDED = {**{k: k + 'έ' for k in ('δ', 'οὐδ', 'μηδ')}, **{k: k + 'ε' for k in ('τ', 'γ', 'οὔτ', 'μήτ', 'εἴτ', 'ὥστ', 'ὅτ')}, 'ἀλλ': 'ἀλλά', 'κατ': 'κατά', 'καθ': 'κατά', 'μετ': 'μετά', 'μεθ': 'μετά', 'παρ': 'παρά', 'ἐπ': 'ἐπί', 'ἐφ': 'ἐπί',
          'ἀπ': 'ἀπό', 'ἀφ': 'ἀπό', 'ὑπ': 'ὑπό', 'ὑφ': 'ὑπό', 'δι': 'διά', 'ἀντ': 'ἀντί', 'ἀνθ': 'ἀντί', 'ἀμφ': 'ἀμφί', 'ταῦτ': 'οὗτος', 'τοῦτ': 'οὗτος', 'ἄρ': 'ἄρα', 'ἆρ': 'ἆρα', 'ποτ': 'ποτέ', 'τότ': 'τότε', 'μ': 'ἐγώ', 'σ': 'σύ'}


# ---------- the word lists, unit by unit ----------
def share(L, H, W, US):
    """which words belong to which unit: those it names, then the most useful ones left"""
    by = {bare(x['w'], L): x for x in W}; got = {}; taken = {}
    for U in US:
        for w in U['words']:
            b = bare(w, L)
            if b not in by: errs.append(f'{L}/{U["nn"]}.txt: {w} is not in the word list'); continue
            if b in taken: continue                 # named twice: it stays in the first unit
            taken[b] = U['nn']; got.setdefault(U['nn'], []).append(by[b])
    rest = iter([x for x in W if bare(x['w'], L) not in taken])
    for U in US:
        size = next(int(l[4]) for l in H['levels'] if int(l[2]) <= int(U['nn']) <= int(l[3])); G = got.setdefault(U['nn'], [])
        while len(G) < size:
            x = next(rest, None)
            if not x: break
            G.append(x)
    return got


def short(gl, cap=44):
    out = []
    for g in gl:
        g = re.sub(r'\([^()]*\)', '', re.sub(r'\([^()]*\)', '', g)); g = re.split(r'\.\s|:', g)[0]
        for x in re.split(r'[;,]', g):
            x = re.sub(r'\s+', ' ', x).strip(' .')
            if x and len(x) < 40 and x not in out and len(', '.join(out + [x])) <= cap and len(out) < 2: out.append(x)
    return ', '.join(out)


def refresh(L, W, US, got):
    """data.json from the dictionaries: examples, the words of the readings, the forms"""
    D = Dic(L); X = D.load('x') if os.path.exists(os.path.join(CACHE, L + '_x.pkl')) else []; score = D.load('r'); by = {bare(x['w'], L): x for x in W}
    where = {bare(x['w'], L): int(n) for n, G in got.items() for x in G}; rank = {bare(x['w'], L): i for i, x in enumerate(W)}
    memo = {}
    def lemmas(tok):
        b = bare(tok, L); b = ELIDED.get(b.rstrip('’᾽'), b) if L == 'grc' and b[-1:] in '’᾽' else b
        if b in memo: return memo[b]
        s = {bare(w, L) for w, p in D.f.get(b, ()) if p != 'name'}
        if not s:
            for enc in (('me', 'te', 'se', 'nos', 'lo', 'la', 'los', 'las', 'le', 'les') if L == 'es' else ('que', 'ne', 'ue') if L == 'la' else ()):
                if b.endswith(enc) and len(b) > len(enc) + 2:
                    c = b[:-len(enc)]; s = {bare(w, L) for w, p in D.f.get(c, D.f.get(low(nomarks(c)), ())) if p != 'name'}
                    if s: break
        memo[b] = sorted(s | ({b} if b in by else set()), key=lambda w: -score.get(w, 0)); return memo[b]
    # examples: sentences of the course itself, then lines of classical authors or native speakers
    own = []
    for U in US:
        for d in U['d']:
            if not d['gap'] and not re.search(r'\(to |\(', d['q']): own.append((d['a'][0], d['q'], '', 'C'))
        for a, e in (U['read'] or {'p': []})['p']:
            a, e = speaker(a)[1], speaker(e)[1]
            if len(a.split()) <= 13: own.append((a, e, '', 'C'))
    lines = os.path.join(SRC, L + '.lines.txt')
    pool = own + (X if L == 'es' else [])       # only real authors for Latin and Greek
    told = {}
    if os.path.exists(lines):      # sentence | English | author, or without an author: written for the course; "for: word" at the end where the match is not plain
        for p in ([x.strip() for x in l.split('|')] for l in open(lines, encoding='utf-8') if l.strip() and l[0] != '#'):
            to = p.pop()[4:].strip() if p[-1].startswith('for:') else None
            if len(p) in (2, 3): pool.append((p[0], p[1], p[2], 'A') if len(p) == 3 else (p[0], p[1], '', 'W'))
            else: errs.append(f'{L}.lines.txt: {" | ".join(p)[:60]}: needs sentence | English | author'); continue
            if to and bare(to, L) not in by: errs.append(f'{L}.lines.txt: {to} is not in the word list')
            elif to: told[bare(to, L)] = pool[-1]
    no = re.compile(r"\b(kill|suicid|murder|rape|sex|naked|drunk|whore|bitch|shit|fuck|ass|damn|slave|jew|muslim|christian|hitler|nazi|dead|corpse|blood|hell|stupid|idiot|fat|ugly|virgin|circumcis|harlot|fornicat|concubine)\w*", re.I) if L == 'es' else re.compile(r'\b(rape|whore|church|christ|jesus|pope|internet|computer|television|telephone)\w*', re.I)
    skip = os.path.join(SRC, L + '.skip.txt'); skip = {l.strip() for l in open(skip, encoding='utf-8')} if os.path.exists(skip) else set()
    index = {}; info = []
    for f, e, src, lv in pool:
        if f in skip and lv not in ('C', 'W', 'A'): continue
        T = WORD.findall(f)
        if not 2 <= len(T) <= 15 or no.search(e): continue
        ls = [lemmas(t) for t in T]
        hard = [min((where.get(w, 99) for w in s), default=0 if t[0].isupper() else 99) for t, s in zip(T, ls)]
        i = len(info); info.append((f, e, src, lv, hard, len(T), sum(t[0].isupper() for t in T[1:])))
        for t, s in zip(T, ls):
            b = bare(t, L); top = [w for w in s if w in by]
            for w in ({b} if b in by else set()) | set(top[:1]):
                if w == b and top and top[0] != b and score.get(b, 0) < score.get(top[0], 0) * .5: continue
                index.setdefault(w, set()).add(i)
    used = {}; ex = {}
    for U in US:
        u = int(U['nn'])
        for x in got[U['nn']]:
            w = bare(x['w'], L); best = None
            for i in index.get(w, ()):
                f, e, src, lv, hard, n, caps = info[i]; over = [h for h in hard if h > max(u, 3)]
                s = len(over) * 3 + sum(min(h - u, 20) for h in over) * .15 + abs(n - 7) * .4 + caps * .8 + used.get(i, 0) * 4 + {'C': -1.5, 'W': -1.5, 'A': -1}.get(lv, 0) + ('Tom' in f) * 1.5 + (n < 4) * 2 + ('thou' in e.lower() or 'hath' in e) * .5
                if (s < 14 or lv in ('C', 'W', 'A')) and (best is None or (s, i) < best): best = (s, i)
            if w in told and not (best and info[best[1]][3] == 'C' and best[0] < 4): e = told[w]; ex[x['w']] = [e[0], e[1], e[2]] + ([e[2]] if e[3] == 'A' else []); continue
            if best: i = best[1]; used[i] = used.get(i, 0) + 1; ex[x['w']] = [info[i][0], info[i][1], info[i][2]] + ([info[i][2]] if info[i][3] == 'A' else [])
    # every word of the readings
    gl = {}
    for U in US:
        g = gl[U['nn']] = {}
        for a, _ in U['read']['p']:
            for t in WORD.findall(speaker(a)[1]):
                k = low(t)
                if k in g: continue
                s = lemmas(t); mine = [w for w in s if w in by]; b = bare(t, L); mine.sort(key=lambda w: (w != b, -score.get(w, 0)))
                hit = [[by[w]['d'], by[w]['g']] for w in mine[:2]]
                if not hit:
                    for w, p in sorted(D.f.get(b, ()), key=lambda q: -score.get(bare(q[0], L), 0)):
                        m = short(D.g.get((w, p), []))
                        if m and p != 'name': hit = [[w, m]]; break
                if hit: g[k] = hit
    fm = {}
    for U in US:
        fm[U['nn']] = []
        for st, ws in U['f']:
            for w in ws:
                y = w if L != 'la' else lemma(D, w); x = by.get(bare(w, L))
                if x: D.pos[y] = next((q for q in ('noun', 'adj', 'pron', 'verb', 'num') if x['p'].startswith(q)), None)
                q = D.ask(st, y)
                if q: fm[U['nn']].append([st, x['d'] if x else y, x['g'] if x else '', q])
    # Latin is said by the device's Italian voice, which needs to know the stress: long vowels where only one reading exists
    mac = {}
    if L == 'la':
        for t in {t for U in US if U['read'].get('src') for a, _ in U['read']['p'] for t in WORD.findall(a)} | {t for e in ex.values() if e[2] for t in WORD.findall(e[0])}:
            m = D.mac.get(bare(t, L), ())
            if len(m) == 1 and nomarks(list(m)[0]) != list(m)[0]: mac[low(t)] = list(m)[0]
    json.dump({'ex': ex, 'gl': gl, 'forms': fm, 'mac': mac}, open(os.path.join(SRC, L + '.data.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0, sort_keys=True)
    return D


# ---------- Latin for an Italian voice: classical sounds in Italian spelling, with the stress marked ----------
def italian(t, mac):
    def one(m):
        w = low(m.group(0)); w = mac.get(w, w); w = w.replace('æ', 'ae').replace('œ', 'oe').replace('j', 'i')
        v = 'aeiouyāēīōūȳ'; L = 'āēīōūȳ'
        nuc = []; i = 0                                   # the vowels, one per syllable: [where, how many letters, long]
        while i < len(w):
            if w[i] in v and not (w[i] == 'u' and i and w[i - 1] == 'q') and not (w[i] == 'i' and i + 1 < len(w) and w[i + 1] in v and (i == 0 or w[i - 1] in v)):
                two = w[i:i + 2] in ('ae', 'oe', 'au'); nuc.append([i, 2 if two else 1, two or w[i] in L]); i += 2 if two else 1
            else: i += 1
        s = None
        if len(nuc) > 2:
            a = nuc[-2]; between = w[a[0] + a[1]:nuc[-1][0]].replace('h', '').replace('qu', 'q')
            heavy = a[2] or len(between) > 1 and not (len(between) == 2 and between[0] in 'pbtdcgf' and between[1] in 'lr') or 'x' in between
            s = (a if heavy else nuc[-3])[0]
        elif len(nuc) == 2: s = nuc[0][0]
        acc = {'a': 'à', 'e': 'è', 'i': 'ì', 'o': 'ò', 'u': 'ù', 'y': 'ì'}; out = ''
        i = 0
        while i < len(w):
            c = nomarks(w[i]); two = nomarks(w[i:i + 2]); nx = nomarks(w[i + 1:i + 2])
            if two in ('ae', 'oe') and w[i] not in L and w[i + 1] not in L: out += (acc[c] if i == s and len(nuc) > 2 else c) + 'i'; i += 2; continue
            if two in ('ph', 'th', 'rh'): out += c; i += 2; continue
            if two == 'ch': out += 'ch' if nomarks(w[i + 2:i + 3]) in tuple('eiy') else 'c'; i += 2; continue
            if two == 'gn': out += 'ngn' if i else 'n'; i += 2; continue
            if c == 'c' and nx in tuple('eiyao') and (nx in tuple('eiy') or nomarks(w[i + 1:i + 3]) == 'oe' and 0): out += 'ch'
            elif c == 'g' and nx in tuple('eiy'): out += 'gh'
            elif c == 'v': out += 'u'
            elif c == 'x': out += 'cs'
            elif c in acc: out += acc[c] if i == s and len(nuc) > 2 else 'i' if c == 'y' else c
            else: out += c
            i += 1
        return out
    return WORD.sub(one, t)


# ---------- Ancient Greek for the same voice, and in Latin letters for the first units ----------
def letters(t, voice):
    def one(m):
        w = unicodedata.normalize('NFD', low(m.group(0)).rstrip('’᾽')); base = []; out = ''
        for c in w:
            if unicodedata.combining(c): base[-1][1] += c
            else: base.append([c, ''])
        i = 0; rough = lambda k: '\u0314' in base[k][1]; acute = lambda k: any(a in base[k][1] for a in '\u0301\u0300\u0342'); many = sum(b[0] in 'αεηιουω' for b in base) > 1
        V = {'α': 'a', 'ε': 'e', 'η': 'e', 'ι': 'i', 'ο': 'o', 'υ': 'u', 'ω': 'o'}; A = dict(zip('aeiou', 'àèìòù')); C = {'β': 'b', 'δ': 'd', 'ζ': 'sd', 'κ': 'c', 'λ': 'l', 'μ': 'm', 'ν': 'n', 'ξ': 'cs', 'π': 'p', 'ρ': 'r', 'σ': 's', 'ς': 's', 'τ': 't', 'φ': 'p', 'χ': 'c', 'ψ': 'ps', 'θ': 't', 'γ': 'g'}
        T = {'α': 'a', 'ε': 'e', 'η': 'ē', 'ι': 'i', 'ο': 'o', 'υ': 'u', 'ω': 'ō', 'ζ': 'z', 'κ': 'k', 'ξ': 'x', 'φ': 'ph', 'χ': 'kh', 'θ': 'th'}
        for i, (c, k) in enumerate(base):
            nx = base[i + 1][0] if i + 1 < len(base) else ''; pv = base[i - 1][0] if i else ''
            second = pv and c in 'ιυ' and pv + c in ('αι', 'ει', 'οι', 'υι', 'αυ', 'ευ', 'ηυ', 'ου') and '\u0308' not in k and not any(x in base[i - 1][1] for x in '\u0301\u0300\u0342\u0313\u0314')
            first = nx and nx in 'ιυ' and c + nx in ('αι', 'ει', 'οι', 'υι', 'αυ', 'ευ', 'ηυ', 'ου') and '\u0308' not in base[i + 1][1] and not k.strip('\u0345')
            if voice:
                if c in V:
                    if first and c + nx in ('ου', 'ει'): out += '' ; continue
                    if second and pv + c in ('ου', 'ει'): v = 'u' if c == 'υ' else 'e'
                    elif second: out += V[c]; continue
                    else: v = V[c]
                    on = acute(i) or first and acute(i + 1)
                    out += A[v] if on and many else v
                elif c == 'γ' and nx and nx in 'γκχξ': out += 'n'
                elif c in 'κχ' and nx and nx in 'ειη': out += 'ch'
                elif c == 'γ' and nx and nx in 'ειη': out += 'gh'
                else: out += C.get(c, c)
            else:
                if c == 'γ' and nx and nx in 'γκχξ': x = 'n'
                elif c in T: x = T[c] if not (c == 'υ' and not second and not first) else 'y'
                else: x = C.get(c, c)
                if acute(i): x = unicodedata.normalize('NFC', x + ('\u0302' if '\u0342' in k else '\u0301'))
                if '\u0345' in k: x += 'i'
                if i == 0 and (rough(0) or first and rough(1)): x = 'rh' if c == 'ρ' else 'h' + x
                out += x
        return out
    return re.sub(r"[\u0370-\u03ff\u1f00-\u1fff][\u0370-\u03ff\u1f00-\u1fff\u0300-\u036f]*[’᾽]?", one, t)


def h32(s):
    h = 2166136261
    for c in s.encode('utf-16-le')[::2]: h = (h ^ c) * 16777619 & 0xffffffff
    return format(h, 'x')


def build(L, draft=False):
    H = header(L); W = wordlist(L); US = [unit(L, f[:-4]) for f in sorted(os.listdir(os.path.join(SRC, L))) if re.match(r'^\d\d\.txt$', f)]
    if errs and not draft: return None
    got = share(L, H, W, US); D = None
    if errs and not draft: return None
    if os.path.exists(os.path.join(CACHE, L + '_f.pkl')):
        D = refresh(L, W, US, got); known = {bare(x['w'], L) for x in W}
        for U in US: check(L, U, D, known)
    X = json.load(R(SRC, L + '.data.json')); speech = H['speech']; tell = int(H['english first'])
    mean = {}
    for x in W[:sum(len(g) for g in got.values())]: mean.setdefault(x['g'].lower(), []).append(x['w'])
    for g, ws in mean.items():
        if len(ws) > 1 and L == 'es': errs.append(f'{L}.words.txt: {" and ".join(ws)} both mean "{g}"')
    say = (lambda t: italian(t, X['mac'])) if L == 'la' else (lambda t: letters(t, True)) if L == 'grc' else (lambda t: t)
    units = []
    for U in US:
        n = int(U['nn']); cards = []; G = got[U['nn']]; ef = n <= tell       # ef: the card asks for the word in the language; later ones ask what it means
        for x in G:
            sh = re.sub(r',? -\w+(, -\w+)*|\s*\([^)]*\)', '', x['d']) if L == 'es' else re.split(r'[ ,]', x['d'])[0]
            c = {'r': 'w:' + x['w'], 'q': x['g'] if ef else x['d'], 'a': x['d'] if ef else x['g'], 'say': say(re.sub(r'^el/la ', 'el ', sh)), 'sl': speech}
            if not ef: c['rv'] = 1
            e = X['ex'].get(x['w'])
            if e: c['ex'] = e[:2] + ([say(e[0])] + e[3:] if L != 'es' else [])
            if L == 'grc' and n <= 10: c['tr'] = letters(sh, False)
            same = [y for y in G if y is not x and y['p'] == x['p']]; k = G.index(x); same = same[k % max(1, len(same)):] + same[:k % max(1, len(same))]
            o = [y['d' if ef else 'g'] for y in same + [y for y in G if y is not x and y not in same]]
            c['w'] = [y for y in dict.fromkeys(o) if y != c['a']][:5]; cards.append(c)
        for d in U['d']:
            full = re.sub(r'\s*\([^)]*\)', '', d['q']).replace('___', d['a'][0]) if d['gap'] else d['a'][0]
            c = {'r': 'd:' + h32(d['q']), 'q': d['q'], 'a': d['a'][0], 'ty': 1, 'say': say(full), 'sl': speech}
            if len(d['a']) > 1: c['or'] = d['a'][1:]
            if d['x']: c['x'] = d['x']
            cards.append(c)
        rd = U['read']; p = [[speaker(a)[0], speaker(a)[1], speaker(e)[1]] + ([say(speaker(a)[1])] if L != 'es' else []) for a, e in rd['p']]
        o = {'id': f'{L}-{U["nn"]}', 'n': U['name'], 'sum': [s if s[2] else s[:2] for s in U['sum']], 'cards': cards, 'read': {'t': rd['t'], 'p': p, 'gl': X['gl'][U['nn']], 'q': U['q']}, 'forms': X['forms'][U['nn']], 'talk': U['talk']}
        if rd.get('src'): o['read']['src'] = rd['src']
        json.dump(o, open(os.path.join(OUT, 'decks', o['id'] + '.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
        lv = next(i for i, l in enumerate(H['levels'], 1) if int(l[2]) <= n <= int(l[3]))
        units.append({'id': o['id'], 'n': o['n'], 'lv': lv, 'goal': U['goal'], 'size': len(cards), 'words': len(G)})
    no = [x['w'] for g in got.values() for x in g if x['w'] not in X['ex']]
    print(f'{H["name"]}: {len(units)} units, {sum(u["words"] for u in units)} words, {sum(len(U["d"]) for U in US)} drills, {len(no)} words without an example')
    return {'id': L, 'n': H['name'], 'native': H['native'], 'speech': speech, 'lang': H['lang'], 'goal': H['goal'], 'time': H['time'], 'levels': [[l[0], l[1]] for l in H['levels']], 'about': H.get('about', []), 'more': H.get('more', []), 'units': units}


if __name__ == '__main__':
    # python tools/build_courses.py es: only these languages, the others stay as they are. --draft: build in spite of problems, to look at it
    if set(sys.argv[1:]) - {*LANGS, '--draft'}: sys.exit(f'usage: build_courses.py [--draft] [{" ".join(LANGS)}]   or   build_courses.py --check <lang> <NN> …')
    only = [a for a in sys.argv[1:] if a in LANGS] or LANGS; draft = '--draft' in sys.argv; f = os.path.join(OUT, 'langs.json')
    have = {x['id']: x for x in json.load(open(f, encoding='utf-8'))} if os.path.exists(f) else {}
    have.update({L: x for L, x in ((L, build(L, draft)) for L in only) if x})
    if errs: print('\n'.join(errs))
    if errs and not draft: sys.exit(1)
    json.dump([have[L] for L in LANGS if L in have], open(f, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
