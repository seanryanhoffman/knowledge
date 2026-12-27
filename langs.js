/* The full language courses of Learn (Spanish, French, Chinese, Hindi, Arabic, Latin, Ancient Greek): the course page, and what a unit has that other subjects do not:
   lessons with tables, a reader where every word can be tapped, typed practice, and a scene to act out with an AI.
   learn.js owns the cards, the quiz and the review, and hands its helpers over in X. The units are written in
   tools/courses/ and built by tools/build_courses.py into data/learn/langs.json and data/learn/decks/<lang>-NN.json. */
window.Langs = (function () {
  let L = [];
  const get = id => L.find(x => x.id === id);
  /* the units as subjects of Learn: each builds on the one before it */
  const load = J => { L = J || []; return L.flatMap(g => g.units.map((u, i) => ({id: u.id, n: u.n, lg: g.id, no: i + 1, tag: g.n + ' ' + g.levels[u.lv - 1][0], goal: u.goal, size: u.size, words: u.words, need: i ? [g.units[i - 1].id] : [], sum: [[u.goal, '', '']]}))); };

  const old = lg => lg === 'la' || lg === 'grc', script = {zh: 1, hi: 1, ar: 1};      // nobody's mother tongue; and those not in Latin letters
  const pref = (k, v) => { try { if (v === undefined) { const x = localStorage.getItem('langs.' + k); return x == null ? null : x === '1'; } localStorage.setItem('langs.' + k, v ? '1' : '0'); } catch (e) {} return null; };

  /* ---------- other scripts on the page ----------
     text in Arabic, Hindi or Chinese gets its language, so that it has its own typeface, size and direction, wherever it stands; Arabic loses its vowel signs if you switched them off */
  const VOW = /[\u064b-\u0652\u0670]/g, vowels = () => pref('vowels') !== false, novow = t => vowels() ? t : t.replace(VOW, '').replace(/\u0671/g, 'ا');
  const AR = /[\u0600-\u06ff](?:[\u0600-\u06ff\s.!:«»()…–-]*[\u0600-\u06ff.!…»])?/g, HI = /[\u0900-\u097f](?:[\u0900-\u097f\s.!?,:…–-]*[\u0900-\u097f.!?…])?/g, ZH = /[\u3400-\u9fff](?:[\u3000-\u303f\u3400-\u9fff\uff00-\uffef“”‘’…—·]*)/g;
  const dress = h => h.replace(AR, t => `<bdi lang="ar">${novow(t)}</bdi>`).replace(HI, t => `<bdi lang="hi">${t}</bdi>`).replace(ZH, t => `<bdi lang="zh-CN">${t}</bdi>`);
  const rtl = t => /^[^\p{L}]*[\u0600-\u06ff]/u.test(t) ? ' dir="rtl"' : '';

  /* ---------- is what you typed right? ----------
     Capitals and punctuation do not matter. Missing accents count as right, with a reminder.
     Latin: long marks, v or u, j or i do not matter, nor does the order of the words. Greek: neither accents, breathings nor order.
     Chinese, Hindi and Arabic can be typed in their script or in Latin letters, the way people do on a phone: tones, long marks and dots may be missing.
     Arabic may leave out the vowel signs, but not get them wrong. c.rm: the answers in Latin letters. */
  const plain = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const tidy = t => String(t).normalize('NFC').toLowerCase().replace(/[’']/g, '').replace(/[^\p{L}\p{N}\s]/gu, ' ').replace(/\s+/g, ' ').trim();
  /* Latin letters, however someone writes them */
  const LAT = {zh: t => plain(t).replace(/v/g, 'u').replace(/[^a-z]/g, ''),
    hi: t => plain(t).replace(/aa/g, 'a').replace(/ee|ii/g, 'i').replace(/oo|uu/g, 'u').replace(/w/g, 'v').replace(/\b(voh|vah)\b/g, 'vo').replace(/\byeh\b/g, 'yah').replace(/\bme\b/g, 'men').replace(/\b(nahi|hu)\b/g, '$1n').replace(/ei/g, 'e').replace(/iye/g, 'ie').replace(/ay/g, 'ai').replace(/rupaia/g, 'rupya').replace(/jn/g, 'gy').replace(/chh/g, 'ch').replace(/ph/g, 'f').replace(/q/g, 'k').replace(/z/g, 'j').replace(/[^a-z]/g, ''),
    ar: t => plain(plain(t).replace(/[235ʿʾ]/g, '').replace(/(^|[\s-]|\b[wfb]?)([aiu]|li|)(th|dh|sh|[tdrzsn])-\3/g, '$1$2l-$3').replace(/([aiuāīū])\s+[ae]l[-\s]/g, '$1l').replace(/\bel[-\s]/g, 'al').replace(/7/g, 'h').replace(/9/g, 's')).replace(/aa/g, 'a').replace(/ee|ii/g, 'i').replace(/oo|ou|uu/g, 'u').replace(/e/g, 'i').replace(/o/g, 'u').replace(/([aiu])\s+[iu](?=[^aiu\s]{2})/g, '$1').replace(/\b([wf]a)-?i(?=[^aiu\s]{2})/g, '$1').replace(/ai/g, 'ay').replace(/au/g, 'aw').replace(/ah\b/g, 'a').replace(/(.)\1/g, '$1').replace(/[^a-z]/g, '')};
  const SCR = {zh: t => t.replace(/[^\p{L}\p{N}]/gu, ''), hi: t => t.replace(/ँ/g, 'ं').replace(/ये(?=\s|$)/g, 'ए').replace(/यी(?=\s|$)/g, 'ई').replace(/[^\p{L}\p{M}\p{N}\s]/gu, ' ').replace(/\s+/g, ' ').trim(),
    ar: t => t.replace(/\u0671/g, 'ا').replace(/[^\p{L}\p{M}\p{N}\s]/gu, ' ').replace(/\s+/g, ' ').trim()};
  const bareAr = t => t.replace(VOW, '').replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي');
  /* the vowels someone typed fit the answer's, sign by sign; what they left out is fine */
  function fits(t, a) {
    const cut = x => [...x.normalize('NFC')].reduce((L, k) => { if (/[\u064b-\u0652\u0670]/.test(k) && L.length) L[L.length - 1][1] += k; else L.push([k, '']); return L; }, []), T = cut(t), A = cut(a);
    return T.length !== A.length || T.every((x, i) => x[0] === 'ا' && (!i || T[i - 1][0] === ' ') || [...x[1]].every(m => m === '\u0652' || A[i][1].includes(m)));
  }
  function matchScript(c, text, lg) {
    const A = [c.a].concat(c.or || []), R = c.rm || [], t = String(text).normalize('NFC').toLowerCase().trim();
    if (/\p{Script=Latin}/u.test(t)) {
      const f = LAT[lg], g = x => x.toLowerCase().replace(/[^\p{L}\p{M}]/gu, ''), L = R.length ? R : A, u = f(t); if (!u) return {ok: false};
      if (L.some(a => g(a) === g(t))) return {ok: true};
      const i = L.findIndex(a => (a = a.normalize('NFC').toLowerCase(), f(a) === u || lg === 'hi' && f(a.replace(/ṛ/g, 'd')) === u));       // बड़ा: bara or bada
      return i < 0 ? {ok: false} : {ok: true, near: lg === 'zh' || !R.length ? L[i] : '', mind: 'With the tones:'};
    }
    const f = x => SCR[lg](x.normalize('NFC')), u = f(t); if (!u) return {ok: false};
    if (A.some(a => f(a) === u)) return {ok: true};
    if (lg === 'hi') { const k = x => x.normalize('NFD').replace(/\u093c/g, ''), near = A.find(a => k(f(a)) === k(u)); return near ? {ok: true, near, mind: 'With its dots:'} : {ok: false}; }
    if (lg === 'ar') { const near = A.find(a => bareAr(f(a)) === bareAr(u) && fits(u, f(a))); return near ? {ok: true, near: near.replace(VOW, '') === u.replace(VOW, '') || SCR.ar(near).replace(VOW, '') === u.replace(VOW, '') ? '' : near, mind: 'Spelled:'} : {ok: false}; }
    return {ok: false};
  }
  function match(c, text, lg) {
    if (script[lg]) return matchScript(c, text, lg);
    const la = old(lg), f = la ? t => plain(tidy(t)).replace(/j/g, 'i').replace(/v/g, 'u').replace(/ς/g, 'σ') : tidy, t = f(text), A = [c.a].concat(c.or || []);
    if (!t) return {ok: false};
    if (A.some(a => f(a) === t)) return {ok: true};
    const near = A.find(a => plain(f(a)) === plain(t)); if (near) return {ok: true, near};
    const bag = x => x.split(' ').sort().join(' ');
    return {ok: la && t.includes(' ') && A.some(a => bag(f(a)) === bag(t))};
  }
  const KEYS = {es: ['á', 'é', 'í', 'ó', 'ú', 'ü', 'ñ', '¿', '¡'], fr: [...'éèêëàâçîïôûùœ']};
  const BOARD = {hi: ['कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह', 'ा ि ी ु ू ृ े ै ो ौ ं ँ ः ् ़ ॉ', 'अआइईउऊऋएऐओऔऑ', 'क्ष त्र ज्ञ श्र ज़ फ़ ड़ ढ़ ।'], ar: ['ابتثجحخدذرزسشصضطظعغفقكلمنهوي', 'أ إ آ ء ؤ ئ ة ى لا', 'َ ِ ُ ّ ْ ً ٍ ٌ ٰ']};
  const board = lg => BOARD[lg] ? `<details class="lkb"${pref('board') ? ' open' : ''}><summary>Keyboard</summary>${BOARD[lg].map(r => `<div class="lkeys" lang="${lg}"${lg === 'ar' ? ' dir="rtl"' : ''}>${(r.includes(' ') ? r.split(' ') : [...r]).map(k => `<button type="button" class="ic" data-key="${k}">${/^\p{M}/u.test(k) ? '◌' + k : k}</button>`).join('')}</div>`).join('')}<div class="lkeys"><button type="button" class="ic lsp" data-key=" ">space</button><button type="button" class="ic" data-key="del" aria-label="Delete">⌫</button></div></details><p class="note lgk">Or type it in Latin letters, the way it sounds${lg === 'ar' ? ': shukran, as-salamu alaykum' : ': namaste, main thik hun'}.</p>` : lg === 'zh' ? '<p class="note lgk">Type characters, or pinyin: ni hao, nǐ hǎo and ni3 hao3 all work.</p>' : '';
  /* Greek from an ordinary keyboard: each Latin letter becomes the Greek one on the spot */
  const GK = {a: 'α', b: 'β', g: 'γ', d: 'δ', e: 'ε', z: 'ζ', h: 'η', q: 'θ', i: 'ι', k: 'κ', l: 'λ', m: 'μ', n: 'ν', x: 'ξ', o: 'ο', p: 'π', r: 'ρ', s: 'σ', t: 'τ', u: 'υ', f: 'φ', c: 'χ', y: 'ψ', w: 'ω', v: 'ς', j: 'ς'};
  const greek = t => t.replace(/[a-z]/gi, x => { const g = GK[x.toLowerCase()]; return x === x.toLowerCase() ? g : g.toUpperCase(); }).replace(/ς(?=\p{L})/gu, 'σ').replace(/σ(?!\p{L})/gu, 'ς');
  function typing(i, lg) { if (lg === 'grc') i.oninput = () => { const a = i.selectionStart, t = greek(i.value); if (t !== i.value) { i.value = t; i.setSelectionRange(a, a); } }; }
  const full = c => /___/.test(c.q) ? c.q.replace(/\s*\([^)]*\)/g, '').replace('___', c.a) : c.a;
  /* a question answered by typing; done: {t: what was typed, ok, near} */
  function typeHTML(X, c, done, back, from, lg) {
    const gap = /___/.test(c.q), cue = gap && (c.q.match(/\(([^)]*)\)/) || [])[1], q0 = gap ? c.q.replace(/\s*\([^)]*\)/, '') : c.q, q = X.tx(q0);
    return `<div class="qz${old(lg) ? ' lgf' : ''}">${from ? `<div class="qfrom">${X.esc(from)}</div>` : ''}${c.top ? `<div class="note">${X.tx(c.top)}</div>` : ''}
      <div class="qq">${c.hear ? `${X.sayBtn(c.say, c.sl)} <span class="note">Write what you hear</span>` : gap ? `<span class="lgq"${rtl(q0)}>${q.replace('___', `<span class="lgap">${done ? X.tx(c.a) : '&nbsp;'}</span>`)}</span>` + (cue ? ` <small>${X.tx(cue)}</small>` : '') : q}</div>
      ${done ? `<div class="qx">${done.ok ? `<b class="ok">Right.</b>${done.near ? ` ${done.mind || 'Mind the accents:'} <b class="lt">${X.tx(done.near)}</b>${/[.。।!?？！]$/.test(done.near) ? '' : '.'}` : ''}` : `<b class="bad">${done.t ? 'Not quite.' : 'The answer:'}</b> ${done.t ? `You wrote “${X.tx(done.t)}”.` : ''}`}
          <div class="lnat2" lang="${X.esc(lg)}">${X.tx(full(c))} ${X.sayBtn(c.say, c.sl)}</div>${c.rm && c.rm[0] && c.rm[0] !== c.a ? `<div class="lrom">${X.esc(c.rm[0])}</div>` : ''}${c.or && !gap ? `<div class="note">Also right: ${c.or.map(X.tx).join(' · ')}</div>` : c.or ? `<div class="note">Also: ${c.or.map(X.tx).join(', ')}</div>` : ''}${c.x ? `<div>${X.tx(c.x)}</div>` : ''}${back ? `<div class="note qnext">Back ${back}</div>` : ''}</div>
          <div class="btns" style="justify-content:center"><button class="btn" data-act="next">Next</button>${done.ok || !done.t ? '' : '<button class="ic" data-act="fix">My answer was right too</button>'}</div>`
        : `<form class="ltype"><input class="in" id="ltin" lang="${X.esc(lg)}" dir="auto" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" aria-label="Your answer" placeholder="${gap ? 'The missing word' : c.hear ? 'What you hear' : 'Type it from memory'}"><button class="btn">Check</button></form>
          ${KEYS[lg] ? `<div class="lkeys">${KEYS[lg].map(k => `<button type="button" class="ic" data-key="${k}">${k}</button>`).join('')}</div>` : board(lg)}${lg === 'grc' ? '<p class="note lgk">Type with an ordinary keyboard: h η · q θ · x ξ · f φ · c χ · y ψ · w ω. Leave out accents and breathings.</p>' : ''}<div class="btns" style="justify-content:center"><button class="ic" data-act="dunno">I don’t know</button></div>`}</div>`;
  }
  const typeKey = k => { const i = document.getElementById('ltin'); if (!i) return; let a = i.selectionStart, b = i.selectionEnd; if (k === 'del') { if (a === b) a = Math.max(0, a - 1); k = ''; } i.value = i.value.slice(0, a) + k + i.value.slice(b); i.focus(); i.setSelectionRange(a + k.length, a + k.length); };

  /* ---------- the course page ---------- */
  const link = (u, t) => `<a href="${u}" target="_blank" rel="noopener">${t}</a>`;
  function home(X, id) {
    const g = get(id), P = X.progress(), st = g.units.map(u => P(u.id)), W = X.wordsOf(id), all = g.units.reduce((s, u) => s + u.words, 0);
    const i = st.findIndex(p => !p.done), cur = g.units.map((u, k) => ({u, p: st[k]})).filter(x => x.p.on && !x.p.done).sort((a, b) => b.p.at - a.p.at)[0] || (i >= 0 ? {u: g.units[i], p: st[i]} : null);
    const nx = cur && X.step(cur.p, X.sub(cur.u.id));
    X.main().innerHTML = `<div class="crumb"><a href="#learn">Learn</a> / Languages</div><h1>${X.esc(g.n)} <small class="lnm" lang="${X.esc(g.lang)}">${X.esc(g.native)}</small></h1><p class="lede">${X.esc(g.goal)}</p>
      <section class="card lstep col"><div class="lgn"><div><b>${W.learned.toLocaleString('en-US')}</b><span>of ${all.toLocaleString('en-US')} words learned</span></div><div><b>${st.filter(p => p.done).length}</b><span>of ${g.units.length} units finished</span></div></div>${X.bar(W.learned, all)}
        ${cur ? `<div class="lcur"><div><span class="note">${X.esc(g.levels[cur.u.lv - 1][0])} · unit ${g.units.indexOf(cur.u) + 1}</span><b>${X.esc(cur.u.n)}</b></div><a class="btn" href="${X.path(cur.u.id, nx[0])}">${nx[1]}</a></div>` : '<p>You have finished every unit. Keep up the daily review, and read, listen and talk.</p>'}</section>
      <p class="note">Every unit has a lesson, words, something to read, typed practice, a conversation and a quiz. The words come back in your daily review. Know some already? Start with any unit.</p>
      ${g.levels.map((l, k) => { const U = g.units.filter(u => u.lv === k + 1), on = cur ? cur.u.lv === k + 1 : !k; return U.length ? `<details class="lbook lgl"${on ? ' open' : ''}><summary>${X.esc(l[0])} · ${X.esc(l[1])} <small>${U.filter(u => P(u.id).done).length} of ${U.length}</small></summary>${U.map(u => { const p = P(u.id); return `<a class="lgu${p.done ? ' done' : ''}" href="${X.path(u.id)}"><i>${p.done ? '✓' : g.units.indexOf(u) + 1}</i><span><b>${X.esc(u.n)}</b><small>${X.esc(u.goal)}</small></span>${p.seen && !p.done ? X.bar(p.seen, p.all) : ''}</a>`; }).join('')}</details>` : ''; }).join('')}
      <h2>How long it takes</h2><p class="tx">${X.esc(g.time)}</p>${g.about.map(a => `<h2>${X.esc(a[0])}</h2><p class="tx">${X.esc(a[1])}</p>`).join('')}
      ${g.more.length ? `<h2>Beyond the course</h2>${g.more.map(m => `<div class="li"><span class="t"><a href="${X.esc(m[1])}" target="_blank" rel="noopener">${X.esc(m[0])} ↗</a><small>${X.esc(m[2])}</small></span></div>`).join('')}` : ''}
      <p class="note lgsrc">Example sentences: the course itself${id === 'es' ? `, and ${link('https://tatoeba.org', 'Tatoeba')} (CC BY 2.0 FR)` : id === 'grc' ? `, and the ancient authors named beside them, from the ${link('https://github.com/PerseusDL/canonical-greekLit', 'Perseus Digital Library')} (CC BY-SA 4.0). Core words: ${link('https://dcc.dickinson.edu/greek-core-list', 'Dickinson College Commentaries')} (CC BY-SA 3.0)` : id === 'la' ? `, and the ancient authors named beside them, from ${link('https://www.thelatinlibrary.com', 'the Latin Library')}. Core words: ${link('https://dcc.dickinson.edu/latin-core-list1', 'Dickinson College Commentaries')} (CC BY-SA 3.0)` : ''}. ${id === 'zh' ? `Meanings and pinyin: based on ${link('https://cc-cedict.org', 'CC-CEDICT')} (CC BY-SA 4.0). Word list: based on the HSK lists` : `Meanings and forms: based on ${link('https://en.wiktionary.org', 'Wiktionary')} (CC BY-SA 4.0)`}. The lessons were written with AI and checked by dictionary and script, not by a teacher: if something looks wrong, ask someone who speaks the language.</p>`;
    X.on('click', () => {});
  }
  /* on Learn's start page */
  const homeHTML = X => !L.length ? '' : `<div class="lgs">${L.map(g => { const P = X.progress(), d = g.units.filter(u => P(u.id).done).length, W = X.wordsOf(g.id); return `<a class="larea" href="#learn/lang/${g.id}"><span class="note">Full course · ${g.units.length} units</span><b>${X.esc(g.n)}</b><small>${d || W.learned ? `${d} units finished · ${W.learned.toLocaleString('en-US')} words learned` : X.esc(g.goal)}</small></a>`; }).join('')}</div>`;

  /* ---------- the lesson ---------- */
  const rich = (X, t, lg) => X.tx(t).replace(/\*([^*]+)\*/g, `<em class="lt" lang="${X.esc(lg)}">$1</em>`);
  const table = (X, T) => `<div class="ltb"><table><thead><tr>${T[0].map(c => `<th>${X.tx(c)}</th>`).join('')}</tr></thead><tbody>${T.slice(1).map(r => `<tr>${r.map(c => `<td>${X.tx(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
  function lesson(X, s, D) {
    const g = get(s.lg);
    X.body(`<section class="lwhy"><p>${X.esc(s.goal)}.</p></section>${D.sum.map(x => `<section class="lsec"><div><h3>${X.tx(x[0])}</h3><p>${rich(X, x[1], g.lang)}</p>${x[2] ? table(X, x[2]) : ''}</div></section>`).join('')}
      <div class="btns lgo"><a class="btn" href="${X.path(s.id, 'cards')}" data-read="1">Next: words</a></div>`);
    X.on('click', e => { if (e.target.closest('[data-read]')) X.note(s.id, {read: Date.now()}); });
  }

  /* ---------- the reader ---------- */
  function read(X, s, D) {
    const g = get(s.lg), T = D.read; let en = false, open = {}, ans = {}, playing = 0, snd = pref('sound');
    if (snd === null) snd = !!T.ro;
    const tap = w => T.gl[w.normalize('NFC').toLowerCase()] ? `<span class="lw" role="button" tabindex="0">${X.esc(w)}</span>` : X.esc(w), one = t => t.split(/([\p{L}\p{M}]+)/u).map((w, i) => i % 2 ? tap(w) : X.esc(w)).join('');
    /* week-end and aujourd'hui are one word if the build says so */
    const words = t => t.split(/([\p{L}\p{M}]+(?:[-'][\p{L}\p{M}]+)+)/u).map((w, i) => i % 2 && T.gl[w.normalize('NFC').toLowerCase()] ? tap(w) : one(w)).join('');
    /* in another script the build gives the words, each with its sound: over the word in Chinese, in a line of its own in Hindi and Arabic */
    const piece = ([w, r]) => { const b = g.id === 'zh' ? `<ruby>${X.esc(w)}<rt>${X.esc(r)}</rt></ruby>` : X.esc(novow(w)); return T.gl[w.normalize('NFC').toLowerCase()] ? `<span class="lw" role="button" tabindex="0" data-w="${X.esc(w)}" data-r="${X.esc(r)}">${b}</span>` : b; };
    const line = p => p[4] ? p[4].map(x => typeof x === 'string' ? X.esc(x) : piece(x)).join('') : words(p[1]);
    const LP = {'،': ',', '؟': '?', '؛': ';', '।': '.'}, sound = p => !p[4] || g.id === 'zh' ? '' : `<p class="lrom">${X.esc(p[4].map(x => typeof x === 'string' ? x.replace(/[،؟؛।]/g, k => LP[k]) : x[1]).join('').replace(/(^|[.!?]\s+)(\p{Ll})/gu, (m, a, b) => a + b.toUpperCase()))}</p>`;
    X.body(`<h2 class="lrt" lang="${X.esc(g.lang)}">${X.tx(T.t)}</h2>${T.src ? `<p class="note">${X.esc(T.src)}</p>` : ''}<p class="note">Read for the story first. Tap a word for its meaning, or a line’s number for the whole line in English.</p>
      <div class="btns lrb"><button class="ic" data-act="en">Show all the English</button>${window.speechSynthesis ? '<button class="ic" data-act="hear">🔊 Hear it all</button>' : ''}${script[g.id] ? `<button class="ic" data-act="snd" aria-pressed="${snd}">${g.id === 'zh' ? 'Pinyin' : 'Latin letters'}</button>` : ''}${g.id === 'ar' ? `<button class="ic" data-act="vow" aria-pressed="${vowels()}">Vowel signs</button>` : ''}</div>
      <div class="lread${script[g.id] ? ' lr-' + g.id : ''}${snd ? ' snd' : ''}">${T.p.map((p, i) => `<div class="lrl" data-i="${i}"><button class="lrn" data-line="${i}" aria-label="Line ${i + 1} in English">${i + 1}</button><div><p lang="${X.esc(g.lang)}"${rtl(p[1])}>${p[0] ? `<b>${X.esc(novow(p[0]))}:</b> ` : ''}${line(p)} ${X.sayBtn(p[3] || p[1], g.speech)}</p>${sound(p)}<p class="lre" hidden>${X.esc(p[2])}</p></div></div>`).join('')}</div>
      <div class="lwp" id="lwp" hidden aria-live="polite"></div>
      <h2>Did you get it?</h2><div class="lrq">${T.q.map((q, i) => `<div class="card" data-q="${i}"><p>${X.tx(q.q)}</p><div class="qopts">${X.shuffle([q.a].concat(q.w)).map(o => `<button class="qo" data-ans="${X.esc(o)}">${X.tx(o)}</button>`).join('')}</div></div>`).join('')}</div>
      <div class="btns lgo"><a class="btn" href="${X.path(s.id, 'practice')}" data-story="1">Next: practice</a></div>`);
    const root = X.main(), $ = q => root.querySelector(q), show = (i, on) => { const l = root.querySelector(`.lrl[data-i="${i}"] .lre`); if (l) l.hidden = !on; open[i] = on; };
    const word = w => { const G = T.gl[(w.dataset.w || w.textContent).normalize('NFC').toLowerCase()]; if (!G) return; root.querySelectorAll('.lw.on').forEach(x => x.classList.remove('on')); w.classList.add('on'); const b = $('#lwp'); b.innerHTML = (w.dataset.r ? `<div class="lrom">${X.esc(w.dataset.r)}</div>` : '') + G.map(x => `<div><b lang="${X.esc(g.lang)}">${X.tx(x[0])}</b> ${X.tx(x[1])}</div>`).join(''); b.hidden = false; };
    X.on('click', e => {
      const w = e.target.closest('.lw'), l = e.target.closest('[data-line]'), a = e.target.closest('[data-ans]'), b = e.target.closest('[data-act]');
      if (w) return word(w);
      if (!e.target.closest('#lwp') && $('#lwp') && !$('#lwp').hidden) { $('#lwp').hidden = true; root.querySelectorAll('.lw.on').forEach(x => x.classList.remove('on')); }
      if (l) return show(+l.dataset.line, !open[l.dataset.line]);
      if (a) { const box = a.closest('[data-q]'), q = T.q[+box.dataset.q]; if (ans[box.dataset.q]) return; ans[box.dataset.q] = 1; box.querySelectorAll('.qo').forEach(o => { o.disabled = true; if (o.dataset.ans === q.a) o.classList.add('ok'); else if (o === a) o.classList.add('bad'); }); return; }
      if (b && b.dataset.act === 'en') { en = !en; T.p.forEach((p, i) => show(i, en)); b.textContent = en ? 'Hide the English' : 'Show all the English'; }
      if (b && b.dataset.act === 'snd') { snd = !snd; pref('sound', snd); $('.lread').classList.toggle('snd', snd); b.setAttribute('aria-pressed', snd); }
      if (b && b.dataset.act === 'vow') { pref('vowels', !vowels()); if (playing) speechSynthesis.cancel(); return read(X, s, D); }
      if (b && b.dataset.act === 'hear') { if (playing) { playing = 0; speechSynthesis.cancel(); b.textContent = '🔊 Hear it all'; return; } playing = X.sayAll(T.p.map(p => p[3] || p[1]), g.speech, i => root.querySelectorAll('.lrl').forEach((x, k) => x.classList.toggle('on', k === i)), () => { playing = 0; b.textContent = '🔊 Hear it all'; }); if (playing) b.textContent = 'Stop'; }
      if (e.target.closest('[data-story]')) X.note(s.id, {story: Date.now()});
    });
    X.on('keydown', e => { if (e.key === 'Enter' && e.target.classList.contains('lw')) word(e.target); });
  }

  /* ---------- practice: typed drills, forms, dictation, and a conversation ---------- */
  const forms = (X, D, lg) => D.forms.flatMap(([set, w, m, F]) => F.map(([who, A, R]) => ({q: `${w}${m ? ` (${m})` : ''}`, top: `${set} · ${who}`, a: A[0], or: A.slice(1), rm: R, ty: 1, say: '', set, w, F})));
  const heard = (D, g) => D.read.p.map(p => ({t: p[1], say: p[3] || p[1], e: p[2], r: p[4] && p[4].map(x => typeof x === 'string' ? x : x[1]).join(' ')})).concat(D.cards.filter(c => c.ex).map(c => ({t: c.ex[0], say: c.ex[2] || c.ex[0], e: c.ex[1], r: c.ex[4]}))).filter(x => g.id === 'zh' ? x.t.length <= 12 : x.t.split(' ').length <= (script[g.id] ? 6 : 9)).map(x => ({q: x.t, hear: 1, a: x.t, rm: x.r ? [x.r] : undefined, x: x.e, ty: 1, say: x.say, sl: g.speech}));
  function talkText(s, D) {
    const g = get(s.lg), u = g.units[s.no - 1], lv = g.levels[u.lv - 1][0];
    return `You are my ${g.n} conversation partner and teacher. I am at level ${lv}: unit ${s.no} of ${g.units.length}, “${s.n}”.

The scene: ${D.talk}

How to do it:
- Speak only ${g.n}${g.how ? `, ${g.how},` : ''} and keep it simple enough for my level: ${u.lv < 3 ? 'one or two short sentences' : 'two to four sentences'} at a time. Then stop and wait for me.
- Lead me to use what this unit teaches: ${D.sum.map(x => x[0]).join('; ')}.
- When I make a mistake, answer what I meant first, then say my sentence correctly once and let me repeat it.
- If I am stuck or write in English, give me a short hint in English and the first word or two in ${g.n}.
- After about ten exchanges, stop. List the three corrections that would help me most, each with a new example, and one thing I did well.

Begin now with your first line in the scene.`;
  }
  function practice(X, s, D, p) {
    const g = get(s.lg), dr = D.cards.filter(c => c.ty), F = forms(X, D, s.lg), H = heard(D, g), voice = window.speechSynthesis && (!X.voices().length || X.voiceFor(g.speech));
    X.body(`${p.score ? `<section class="lwhy"><p>${X.esc(p.score)}</p></section>` : ''}<section class="card lstep"><div><h3>Write it</h3><p>${dr.length} sentences on this unit’s grammar, typed from memory. They come back in your daily review.</p></div><button class="btn" data-go="drills">Start</button></section>
      ${F.length ? `<section class="card lstep"><div><h3>Get the forms automatic</h3><p>${X.esc((t => t[0].toUpperCase() + t.slice(1))([...new Set(D.forms.map(f => f[0]))].join(', ')))}: ten quick ones. Repeat until you no longer have to think.</p></div><button class="btn g" data-go="forms">Start</button></section>` : ''}
      ${voice && H.length > 3 ? `<section class="card lstep"><div><h3>Write what you hear</h3><p>Eight sentences, read aloud${old(s.lg) ? ' by the Italian voice' : ''}. Play them as often as you like.</p></div><button class="btn g" data-go="hear">Start</button></section>` : ''}
      <section class="card lstep col"><div><h3>Say it</h3><p>${X.esc(D.talk)}</p><p>${old(s.lg) ? 'Copy this and paste it into Claude, ChatGPT, Gemini or Grok. Type your side, and say each sentence out loud as you write it.' : 'Copy this, paste it into Claude, ChatGPT, Gemini or Grok, and switch on its voice mode. Speaking is the one thing a page cannot do for you, so do not skip it.'}</p></div><div class="btns" style="margin:0"><button class="btn g" data-go="talk">Copy the conversation prompt</button></div></section>
      <div class="btns lgo"><a class="btn" href="${X.path(s.id, 'quiz')}" data-prac="1">Next: quiz</a></div>${p.lost || ''}`);
    X.on('click', e => {
      const b = e.target.closest('[data-go]'); if (e.target.closest('[data-prac]')) X.note(s.id, {prac: Date.now()}); if (!b) return;
      const k = b.dataset.go; if (k === 'talk') { X.note(s.id, {talk: Date.now()}); return X.copy(talkText(s, D), 'Copied. Paste it into the AI you use.'); }
      X.drill(s, k === 'drills' ? null : X.shuffle(k === 'forms' ? F : H).slice(0, k === 'forms' ? 10 : 8), k);
    });
  }
  const exHTML = (X, c, lg) => c.ex ? `<div class="lex"><span lang="${X.esc(lg)}">${X.tx(c.ex[0])}</span> ${X.sayBtn(c.ex[2] || c.ex[0], c.sl)}${c.ex[4] && pref('sound') !== false ? `<small class="lrom">${X.esc(c.ex[4])}</small>` : ''}<small>${X.esc(c.ex[1])}${c.ex[3] ? ` <i>${X.esc(c.ex[3])}</i>` : ''}</small></div>` : '';
  /* the characters of a Chinese word: what each means and how it is built */
  const partsHTML = (X, c) => c.pt ? `<div class="lpt">${c.pt.map(p => `<div><b lang="zh-CN">${X.esc(p[0])}</b> ${X.esc(p[1])}${p[2] ? ` <small>${X.tx(p[2])}</small>` : ''}</div>`).join('')}</div>` : '';
  document.addEventListener('toggle', e => { if (e.target.classList && e.target.classList.contains('lkb')) pref('board', e.target.open); }, true);
  return {dress, partsHTML, load, get, list: () => L, match, typing, typeHTML, typeKey, full, home, homeHTML, lesson, read, practice, exHTML};
})();
