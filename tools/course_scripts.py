"""Writing systems for tools/build_courses.py: finding the words in Chinese, Hindi and Arabic text, looking them up,
and spelling them in Latin letters.
Chinese is written in tools/courses/zh with a space between words (我 在 北京 工作。), which the build takes out again; a word with
more than one reading can carry its own: 长[zhǎng]. Arabic is written with its vowel signs. Hindi needs nothing special."""
import re, unicodedata

HAN = '\u3007\u3400-\u9fff'
ZH = re.compile(rf'(?:T(?=恤))?[{HAN}]+(?:\[[^\]]*\])?')
HI = re.compile('[\u0900-\u0963\u0971-\u097f]+')
AR = re.compile('[\u0621-\u0652\u0670\u0671]+')
nfc = lambda s: unicodedata.normalize('NFC', s)
strip = lambda s: ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c))


# ---------- Chinese ----------
def zh_show(t):
    """as it is printed: no spaces between words, no readings in brackets"""
    t = re.sub(rf'(?<=[{HAN}])\[[^\]]*\]', '', t)
    c = rf'[{HAN}，。！？、；：“”‘’（）《》…—]'
    return re.sub(rf'(?<={c})[ \u3000]+(?={c}|___)|(?<=___)[ \u3000]+(?={c})', '', t)


TONE = {'a': 'āáǎà', 'e': 'ēéěè', 'i': 'īíǐì', 'o': 'ōóǒò', 'u': 'ūúǔù', 'ü': 'ǖǘǚǜ'}
def tone_marks(s):
    """CC-CEDICT's ni3 hao3 -> nǐhǎo"""
    out = []
    for y in s.split():
        y = y.replace('u:', 'ü').replace('U:', 'Ü'); m = re.match(r'^([A-Za-züÜ]+)([1-5])$', y)
        if not m: out.append(y); continue
        b, t = m.group(1), int(m.group(2)); l = b.lower()
        if t < 5:
            i = l.find('a') if 'a' in l else l.find('e') if 'e' in l else l.find('o') if 'ou' in l else max((l.rfind(v) for v in 'iouü'), default=-1)
            if i >= 0: x = TONE[l[i]][t - 1]; b = b[:i] + (x.upper() if b[i].isupper() else x) + b[i + 1:]
        if out and strip(b[0]).lower() in 'aoe': b = '’' + b
        out.append(b)
    return ''.join(out)


# ---------- Hindi in Latin letters ----------
CONS = dict(zip('कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह', 'k kh g gh ṅ ch chh j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n p ph b bh m y r l v sh sh s h'.split()))
NUKTA = {'क': 'q', 'ख': 'kh', 'ग': 'g', 'ज': 'z', 'ड': 'ṛ', 'ढ': 'ṛh', 'फ': 'f', 'झ': 'zh'}
VOW = dict(zip('अआइईउऊऋएऐओऔऑऍ', 'a ā i ī u ū ri e ai o au ŏ ĕ'.split()))
SIGN = dict(zip('ािीुूृेैोौॉॅ', 'ā i ī u ū ri e ai o au ŏ ĕ'.split()))
def hindi(w):
    """a word by its spelling; the short a that is written but not said is left out"""
    w = unicodedata.normalize('NFD', w); S = []            # [consonant, vowel, nasal]
    i = 0
    while i < len(w):
        c = w[i]; nx = w[i + 1] if i + 1 < len(w) else ''
        if c in CONS:
            if nx == '\u093c': S.append([NUKTA.get(c, CONS[c]), 'a', '']); i += 1
            else: S.append([CONS[c], 'a', ''])
        elif c == '\u094d' and S: S[-1][1] = ''
        elif c in SIGN and S: S[-1][1] = SIGN[c]
        elif c in VOW: S.append(['', VOW[c], ''])
        elif c in '\u0901\u0902' and S: S[-1][2] = c
        elif c == '\u0903' and S: S[-1][2] = 'h'
        i += 1
    n = len(S); inherent = [s[1] == 'a' and s[0] != '' for s in S]
    if n > 1 and inherent[-1] and not S[-1][2] and (S[-2][1] != '' or S[-1][0] not in ('y', 'r')) and not (S[-1][0] == 'y' and S[-2][1] == 'ī'): S[-1][1] = ''
    for k in range(n - 2, 0, -1):                          # a between vowel-consonant and consonant-vowel
        if inherent[k] and not S[k][2] and S[k - 1][1] and S[k + 1][0] and S[k + 1][1] and S[k][1]: S[k][1] = ''
    out = ''
    for k, (c, v, m) in enumerate(S):
        nx = S[k + 1][0] if k + 1 < n else ''
        out += c + v + ('' if not m else 'h' if m == 'h' else 'ṅ' if not nx or m == '\u0901' else 'm' if nx[0] in 'pbmv' else 'ṇ' if nx[0] in 'ṭḍ' else 'n' if nx[0] in 'tdncjsz' else 'ṅ')
    return out


def hindi_said(r):
    """the dictionary's romanization in the course's spelling"""
    r = unicodedata.normalize('NFD', r); r = re.sub('\u0360([iu])', '\\1\u0303', r); r = re.sub('([aeiou]\u0304?)([iu]?)\u0303', '\\1\\2n\u0307', re.sub('([aeiou])\u0303(\u0304)', '\\1\\2\u0303', r)); r = nfc(r)
    r = re.sub(r'ch', 'ChH', r); r = re.sub(r'c(?!h)', 'ch', r).replace('ChH', 'chh')
    return r.replace('ś', 'sh').replace('ṣ', 'sh').replace('ŕ', 'ri').replace('ġ', 'g').replace('x', 'kh')


# ---------- Hindi verbs, by rule ----------
def hindi_forms(kind, v):
    """[[who, [forms]]] for a verb in -ना"""
    if not v.endswith('ना'): return None
    s = v[:-2]; end = s[-1]; vowel = end in 'ािीुूेो' or end in VOW
    short = s[:-1] + {'ी': 'ि', 'ू': 'ु'}[end] if end in 'ीू' else s
    irr = {'कर': 'कि', 'जा': 'ग', 'दे': 'दि', 'ले': 'लि', 'हो': 'हु'}.get(s)
    if s == 'हो': past = ['हुआ', 'हुए', 'हुई', 'हुईं']
    elif s == 'जा': past = ['गया', 'गए', 'गई', 'गईं']
    elif irr: past = [irr + 'या', irr + 'ए', irr[:-1] + 'ी', irr[:-1] + 'ीं']
    elif end in 'ी': past = [short + 'या', short + 'ए', s, s + 'ं']
    elif vowel and end != 'ू': past = [s + 'या', s + 'ए', s + 'ई', s + 'ईं']
    elif end == 'ू': past = [short + 'आ', short + 'ए', short + 'ई', short + 'ईं']
    else: past = [s + 'ा', s + 'े', s + 'ी', s + 'ीं']
    if end == 'ी': sub = [short + 'ऊँ', short + 'ए', short + 'एँ', short + 'यो']
    elif s in ('दे', 'ले'): c = s[0]; sub = [c + 'ूँ', c + 'े', c + 'ें', c + 'ो']
    elif s == 'हो': sub = ['होऊँ', 'हो', 'हों', 'हो']
    elif vowel: sub = [short + 'ऊँ', short + 'ए', short + 'एँ', short + 'ओ']
    else: sub = [s + 'ूँ', s + 'े', s + 'ें', s + 'ो']
    m = lambda x, f: [x, f]
    who = ['मैं', 'तू, वह', 'हम, आप, वे', 'तुम']; be = ['हूँ', 'है', 'हैं', 'हो']
    ta = lambda i: [s + ('ता' if i < 2 else 'ते'), s + 'ती']
    if kind == 'present': return [[w, [f'{x} {be[i]}' for x in ta(i)]] for i, w in enumerate(who)]
    if kind == 'continuous': return [[w, [f'{s} {x} {be[i]}' for x in (('रहा', 'रही') if i < 2 else ('रहे', 'रही'))]] for i, w in enumerate(who)]
    if kind == 'past habit': return [['वह (m)', [s + 'ता था']], ['वह (f)', [s + 'ती थी']], ['वे (m)', [s + 'ते थे']], ['वे (f)', [s + 'ती थीं']]]
    if kind == 'simple past': return [[w, [x]] for w, x in zip(('masculine, one', 'masculine, several', 'feminine, one', 'feminine, several'), past)]
    if kind == 'future':
        F = sub[:]; F[1] = 'हो' if s == 'हो' else F[1]; F = [F[0] + 'गा', F[1] + 'गा', F[2] + 'गे', F[3] + 'गे']
        return [[w, [x, re.sub('(गा|गे)$', 'गी', x)]] for w, x in zip(who, F)]
    if kind == 'subjunctive': return [[w, [x]] for w, x in zip(who, sub)]
    if kind == 'commands':
        p = {'कर': 'कीजिए', 'दे': 'दीजिए', 'ले': 'लीजिए', 'पी': 'पीजिए'}.get(s, short + ('इए' if vowel else 'िए'))
        return [['तू', [s]], ['तुम', [sub[3]]], ['आप', [p, p.replace('िए', 'िये').replace('इए', 'इये')]]]
    return None


# ---------- Arabic ----------
SUN = 'تثدذرزسشصضطظلن'
SHORT = '\u064b\u064c\u064d\u064e\u064f\u0650'
MARKS = SHORT + '\u0651\u0652\u0670'
naked = lambda s: re.sub(f'[{MARKS}\u0640]', '', s.replace('\u0671', 'ا'))
def ar_key(s):
    """one spelling for every way of writing the same vowelled form: no sukūn, no vowel that a long vowel already shows, no final case or mood vowel, no article"""
    s = nfc(s).replace('\u0671', 'ا').replace('\u0640', '').replace('\u0652', '').replace('\u0670', '')
    s = re.sub('\u064eا', 'ا', s); s = re.sub('ا\u064b$', 'ا', s); s = re.sub('\u064b(?=[اى]$)', '', s)
    s = re.sub(f'\u0650ي(?![{SHORT}\u0651])', 'ي', s); s = re.sub(f'\u064fو(?![{SHORT}\u0651])', 'و', s); s = re.sub('\u064e(?=[ىة])', '', s)
    s = re.sub(f'^ا[{SHORT}]', 'ا', s)
    s = re.sub(f'[{SHORT}]+(?=\u0651?$)', '', s) if len(s) > 2 else s
    s = re.sub('\u0651$', '', s)
    if s.startswith('ال') and len(naked(s)) > 3:
        t = s[2:]; s = 'ال' + (t[0] + re.sub(f'^([{SHORT}]?)\u0651', r'\1', t[1:]) if t[0] in SUN else t)
    return s
def ar_cores(w):
    """a word as written -> the forms it may be without what is glued to it: and, so, in, to, like, will; my, your, his ..."""
    w = nfc(w); out = [w]; seen = {w}
    def add(x):
        if x and len(naked(x)) > 1 and x not in seen: seen.add(x); out.append(x)
    for p in ('وَ', 'فَ', 'أَ'):
        if w.startswith(p): add(w[2:])
    for x in list(out):
        for p in ('بِ', 'لِ', 'كَ', 'سَ', 'لَ'):
            if x.startswith(p): add(x[2:])
        if x.startswith('لِل'): add('ال' + x[3:].lstrip('\u0652')); add(x[2:]); add('ال' + x[2:])
    for x in list(out):
        for q in ('نِي', 'ِي', 'كَ', 'كِ', 'ك', 'هُ', 'هِ', 'ه', 'هَا', 'نَا', 'كُمْ', 'كُم', 'هُمْ', 'هُم', 'هِمْ', 'هِم', 'هُنَّ', 'هِنَّ', 'كُنَّ', 'كُمَا', 'هُمَا', 'هِمَا', 'يَ', 'ي'):
            if x.endswith(q) and len(naked(x)) > len(naked(q)) + 1:
                y = x[:-len(q)]; add(y); b = re.sub(f'[{SHORT}\u0652]+$', '', y)
                if b.endswith('ت'): add(b[:-1] + 'ة')
                if b.endswith('ا'): add(b[:-1] + 'ى')
                if b.endswith('و'): add(b + 'ا')
                if b.endswith(('ئ', 'ؤ')): add(b[:-1] + 'ء')
                if b.endswith('ي'): add(b[:-1] + 'ى')
                add(b + 'ن'); add(b + 'نَ')
    return out


LET = dict(zip('بتثجحخدذرزسشصضطظعغفقكلمنه', 'b t th j ḥ kh d dh r z s sh ṣ ḍ ṭ ẓ ʿ gh f q k l m n h'.split()))
def arabic(w):
    """a vowelled word in Latin letters"""
    s = nfc(w).replace('\u0640', '').replace('\u0671', 'ا').replace('م\u0650ائ', 'م\u0650ئ'); L = []          # [letter, marks]; مائة is said miʾa
    for c in s:
        if c in MARKS and L: L[-1][1] += c
        elif c not in MARKS: L.append([c, ''])
    m = re.match(f'^(?:([وفبت])[{SHORT}])?ا[{SHORT}]?ل\u0652?ل[{MARKS}]*ه([{SHORT}]?)$', s)
    if m: return ({'و': 'wa', 'ف': 'fa', 'ب': 'bi', 'ت': 'ta'}[m[1]] if m[1] else 'a') + 'llāh' + {'': '', '\u064e': 'a', '\u064f': 'u', '\u0650': 'i'}.get(m[2], '')
    if naked(s) == 'لله': return 'lillā' + ('hi' if s.endswith('\u0650') else 'h')
    out = ''; i = 0; V = {'\u064e': 'a', '\u064f': 'u', '\u0650': 'i', '\u064b': 'an', '\u064c': 'un', '\u064d': 'in'}
    pre = 0; bare = [x[0] for x in L]
    if bare[:2] == ['ل', 'ل'] and len(L) > 3 and '\u0650' in L[0][1] and (L[1][1].strip('\u0652') == '' or '\u0651' in L[1][1]):      # lil-
        rest = arabic('ا' + s[s.index('ل', 1):] if L[1][1].strip('\u0652') == '' else 'الْ' + s[s.index('ل', 1):]); return 'li' + rest[1:]
    # the article, also after wa-, fa-, bi-, ka- and in lil-
    for k in range(0, 3):
        if bare[k:k + 2] == ['ا', 'ل'] and len(L) > k + 2 and (k == 0 or all(b in 'وفبك' and m for b, m in L[:k])) and (not L[k + 1][1].strip('\u0652') or bare[k + 2] == 'ا') and not (L[k][1] and k == 0 and L[k][1] != '\u064e'): pre = k + 1; break
    while i < len(L):
        c, m = L[i]; v = ''.join(V.get(x, '') for x in m); nx = L[i + 1][0] if i + 1 < len(L) else ''; nm = L[i + 1][1] if i + 1 < len(L) else ''
        if pre and i == pre - 1:
            n = L[i + 2][0]; out += ('' if out else 'a') + (LET[n] if n in SUN and '\u0651' in L[i + 2][1] else 'l') + '-'
            if n in SUN and '\u0651' in L[i + 2][1]: L[i + 2][1] = L[i + 2][1].replace('\u0651', '')
            if L[i + 2][0] == 'ا': out += V.get(L[i + 1][1][:1], 'i') if L[i + 1][1].strip('\u0652') else 'i'; i += 1      # al-i..., the joined alif is silent
            i += 2; continue
        dag = '\u0670' in m
        if c == 'ا':
            if i == 0: out += v or 'i'
            elif i == 1 and not v and L[0][0] in 'وفبلك' and len(L) > 3 and '\u0652' in nm: pass       # wa + ismī
            elif out[-1:] == 'a': out = out[:-1] + 'ā'
            elif out.endswith('an') and '\u064b' in L[i - 1][1]: pass
            elif i == len(L) - 1 and L[i - 1][0] == 'و': pass                # the silent alif of -ū
            elif m and '\u064b' in m: out += 'an'
            elif not out.endswith(('ā', 'ū', 'ī')): out += 'ā'
        elif c == 'آ': out += ('ʾ' if out else '') + 'ā'
        elif c == 'ى': out = out[:-1] + 'ā' if out[-1:] == 'a' else out + ('' if out.endswith('an') else 'ā')
        elif c == 'ة': out += ('' if out[-1:] in 'aā' else 'a') + ('t' + v if v else '')
        elif c in 'أإءؤئ': out += ('ʾ' if out else '') * (2 if '\u0651' in m else 1) + (v or ('i' if c == 'إ' and not out else 'a' if c == 'أ' and not out else ''))
        elif c in 'وي':
            x = 'w' if c == 'و' else 'y'; lv = 'u' if c == 'و' else 'i'
            if not v and not dag and '\u0651' not in m and out[-1:] == lv and L[i - 1][1]: out = out[:-1] + {'u': 'ū', 'i': 'ī'}[lv]
            elif not v and not dag and '\u0651' not in m and '\u0652' not in m and '\u0652' not in L[i - 1][1] and out and out[-1] not in 'aāiuūī-' and not (nx == 'ا' and i + 1 < len(L)): out += {'u': 'ū', 'i': 'ī'}[lv]
            elif '\u0651' in m and out[-1:] == lv: out += x * 2 + v
            else: out += x * (2 if '\u0651' in m else 1) + v
        elif c in LET: out += LET[c] * (2 if '\u0651' in m else 1) + v
        else: out += c
        if dag and out[-1:] == 'a': out = out[:-1] + 'ā'
        elif dag: out += 'ā'
        i += 1
    return re.sub('iyy$', 'ī', re.sub('ʿʿ', 'ʿʿ', out))


def joined(before, w, r):
    """fī + al-bayt -> fī l-bayt: the joined alif is silent after a vowel"""
    return re.sub('^[aiu]', '', r) if w[:1] in 'ا\u0671' and w[:2] != 'ا\u064b' and before[-1:] in 'aiuāīū' else r


def ar_plain(t):
    """as real books print it: without vowel signs"""
    return re.sub(f'[{MARKS}]', '', t)


# ---------- what tools/build_courses.py asks ----------
class Rom:
    """how the words of a text are said, in Latin letters"""
    def __init__(s, L, said=None): s.L, s.said, s.own = L, said or {}, {}
    def word(s, t):
        """t as it stands in the source, with its own reading in brackets if it has one"""
        if s.L == 'zh':
            m = re.match(r'^([^\[]+)(?:\[([^\]]*)\])?$', t); w = m[1]
            if m[2]: return m[2]
            if w in s.own: return s.own[w]
            if w in s.said: return s.said[w][0]
            if len(w) == 2 and w[0] == w[1]: x = s.word(w[0]); return x + strip(x).replace('u\u0308', 'ü')        # 试试: the second is light
            out = ''                                       # not a word of the dictionary: the longest pieces that are
            while w:
                n = next((n for n in range(len(w), 0, -1) if w[:n] in s.own or w[:n] in s.said), 1); x = s.own.get(w[:n]) or s.said.get(w[:n], [w[:n]])[0]
                out += ('’' if out and strip(x[0]).lower() in 'aoe' else '') + (x if not out else x.lower()); w = w[n:]
            return out
        if s.L == 'hi': return s.own.get(t) or s.said.get(t) or hindi(t)
        return s.own.get(t) or arabic(t)
    def pieces(s, t):
        """[text between, [word, how it is said], text between, ...] as it is shown"""
        rx = {'zh': ZH, 'hi': HI, 'ar': AR}[s.L]; out = []; at = 0
        gap = (lambda x: re.sub(r'[ \u3000]+', '', x) if not re.search('[A-Za-z0-9]', x) else x.strip()) if s.L == 'zh' else lambda x: x
        for m in rx.finditer(t):
            g = gap(t[at:m.start()]); at = m.end()
            if g: out.append(g)
            out.append([re.sub(r'\[.*', '', m[0]), s.word(m[0])])
        g = gap(t[at:]); out += [g] if g else []
        if s.L == 'ar':
            for i in range(2, len(out)):
                if type(out[i]) is list and out[i - 1] == ' ' and type(out[i - 2]) is list:
                    if out[i - 2][0][-1:] == 'ة' and re.match('ال(?!آن|ْ?آن|ْيَوْم)', out[i][0]) and not re.match('[وفبلك]?َ?ِ?ال|لِل', out[i - 2][0]): out[i - 2][1] += 't'       # sayyārat al-mudīr
                    out[i][1] = joined(out[i - 2][1], *out[i])
        return out
    def line(s, t):
        """a whole sentence in Latin letters"""
        P = str.maketrans('，。！？、；：“”‘’《》؟،؛।', ',.!?,;:""\'\'""?,;.')
        rx = {'zh': ZH, 'hi': HI, 'ar': AR}[s.L]; r = ''.join(x if isinstance(x, str) else x[1] for x in s.pieces(t)) if s.L == 'ar' else rx.sub(lambda m: s.word(m[0]), t); r = r.translate(P); r = re.sub(r'\s+([,.!?;:])', r'\1', re.sub(r'\s+', ' ', r)).strip()
        if s.L == 'zh': r = re.sub(r'([,.?!;:])(?=\w)(?<!\d.)', r'\1 ', r)
        r = re.sub(r'(?<=\w)\[[^\]]*\]', '', r); r = re.sub(r'(^|[.!?]\s+|")([a-zāīūōēǎáàǒóòěéèḥḍṭṣẓśṛ])', lambda m: m[1] + m[2].upper(), r)
        return r
