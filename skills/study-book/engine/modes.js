/* study-book additions: looks, icons, study modes (skim, step by step, focus, listen), search, backup, shortcuts.
   build.py inlines this inside template.html's closure, so it shares its helpers ($, h, md, S, store, BOOK, TOPICS...). */

/* ---------- looks ---------- */
const GF = 'https://fonts.googleapis.com/css2?display=swap&family=';
/* build.py reads the look names from this object.
   sw: swatch [page, ink, accent]; auto: theme used when the reader leaves Theme on Auto (default: the system's) */
const LOOKS = {
  modern: {label: N('Modern'), sw: ['#fff', '#14202b', '#0b6e75'], url: GF + 'Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@600;700;800'},
  notebook: {label: N('Notebook'), sw: ['#fff1b0', '#2450b8', '#f0a0a0'], url: GF + 'Nunito:ital,wght@0,400;0,600;0,700;0,800;1,400&family=Patrick+Hand'},
  library: {label: N('Library'), auto: 'dark', sw: ['#0f1a2e', '#f3ead6', '#d4af6a'], url: GF + 'Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500;1,600&family=Lora:ital,wght@0,400;0,600;0,700;1,400'},
  reader: {label: N('Reader'), sw: ['#e6e8e4', '#1d1f1c', '#bcc0b8'], url: GF + 'Literata:ital,opsz,wght@0,7..72,400;0,7..72,500;0,7..72,600;0,7..72,700;1,7..72,400'},
  manual: {label: N('Manual'), sw: ['#fff', '#12161a', '#ffc91f'], url: GF + 'Barlow:ital,wght@0,400;0,600;0,700;1,400&family=Barlow+Semi+Condensed:wght@500;700'},
  contrast: {label: N('High contrast'), sw: ['#000', '#fff', '#ffe600'], url: GF + 'Atkinson+Hyperlegible:ital,wght@0,400;0,700;1,400;1,700'}};
const WEBFONTS = __WEBFONTS__; // false in --offline builds: the book then makes no network requests
const curLook = () => LOOKS[S.look] ? S.look : matchMedia('(prefers-contrast: more)').matches ? 'contrast' : LOOKS[(BOOK.meta || {}).look] ? BOOK.meta.look : 'modern';
function loadFont(id, url) { if (!WEBFONTS || !url || document.getElementById(id)) return; const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = url; l.id = id; document.head.append(l); }
function applyTheme() {
  const r = document.documentElement, lk = curLook();
  r.setAttribute('data-look', lk); loadFont('look-' + lk, LOOKS[lk].url);
  r.setAttribute('data-theme', S.theme !== 'auto' ? S.theme : LOOKS[lk].auto || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
  r.style.setProperty('--fs', S.fs + 'px'); applyFont(); themeCbs.forEach(cb => { try { cb(); } catch (e) {} });
}
const lookPicker = () => h('div', {class: 'looks', role: 'group', 'aria-label': T('Look')}, Object.entries(LOOKS).map(([k, l]) =>
  h('button', {type: 'button', 'data-k': k, 'aria-pressed': String(k === curLook()), onclick: e => { S.look = k; store.set('look', k); applyTheme(); $$('button', e.currentTarget.parentNode).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.k === k))); }},
    h('i', {'aria-hidden': 'true', style: 'background:' + l.sw[0] + ';color:' + l.sw[1] + ';border-color:' + l.sw[2]}, 'Aa'), T(l.label))));

/* ---------- icons (24px grid, drawn with the text colour) ---------- */
const ICONS = {
  home: 'M4 11l8-7 8 7v9h-5v-6H9v6H4z', cards: 'M8 4h12v12H8zM4 8v12h12', quiz: 'M4 20l1-4L16 5l3 3L8 19zM14 7l3 3', clock: 'M12 21a8 8 0 100-16 8 8 0 000 16zM12 9v4l3 2M9 2h6',
  sheet: 'M6 3h9l4 4v14H6zM9 11h7M9 15h7M14 3v5h5', pattern: 'M4 7h12l-3-3M20 17H8l3 3', book: 'M5 4h5a2 2 0 012 2v14a2 2 0 00-2-2H5zM19 4h-5a2 2 0 00-2 2v14a2 2 0 012-2h5z',
  search: 'M11 18a7 7 0 100-14 7 7 0 000 14zM16 16l5 5', menu: 'M4 7h16M4 12h16M4 17h16', sliders: 'M4 7h9M17 7h3M4 17h3M11 17h9M15 5v4M9 15v4',
  listen: 'M4 10v4h4l5 4V6L8 10zM16 9a4 4 0 010 6M18.500 6.500a8 8 0 010 11', pause: 'M8 5v14M16 5v14', play: 'M7 5l12 7-12 7z', stop: 'M6 6h12v12H6z', back: 'M14 6l-6 6 6 6', fwd: 'M10 6l6 6-6 6',
  focus: 'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5', print: 'M7 9V4h10v5M7 17H4V9h16v8h-3M7 14h10v6H7z', bulb: 'M9 18h6M10 21h4M8 14a6 6 0 118 0l-1 2H9z'};
const ic = n => '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="' + ICONS[n] + '"/></svg>';

/* ---------- quizzes, tests and flashcards can be switched off by the reader (Settings) ---------- */
const HAS = {quizzes: F.quizzes, flashcards: F.flashcards, test: F.test}; // what the book offers
S.practice = store.get('practice', true) !== false;
const applyPractice = () => Object.keys(HAS).forEach(k => { F[k] = HAS[k] && S.practice; });
function setPractice(on) { S.practice = on; store.set('practice', on); applyPractice(); rerender(); }
applyPractice();

/* ---------- anchors: every block, example and heading gets one, so search and the outline can link to it ---------- */
{ let n = 0; const walk = bs => (bs || []).forEach(b => { b._id = '_' + (++n); walk(b.blocks); }); TOPICS.forEach(t => { walk(t.blocks); walk(t.examples); }); }
const anchorId = b => b.id || b._id;
function outlineHTML(t) {
  const L = (t.blocks || []).filter(b => b.type === 'heading' && showAt(b)).map(b => [anchorId(b), b.text]);
  if (F.examples && (t.examples || []).length) L.push(['examples', T('Worked examples')]);
  if ((t.keyPoints || []).length) L.push(['summary', T('Summary')]);
  if (F.quizzes && (t.quiz || []).length) L.push(['quiz', T('Exercises')]);
  return L.length < 2 ? '' : '<div class="outline">' + L.map(([id, x]) => '<a href="#t-' + esc(t.id) + '--' + esc(id) + '" data-a="a-' + esc(id) + '">' + mdi(x) + '</a>').join('') + '</div>';
}
function jump(id) {
  const el = document.getElementById(id); if (!el) return;
  for (let d = el.closest('details'); d; d = d.parentElement.closest('details')) d.open = true;
  const u = UNITS_.findIndex(us => us.some(x => x === el || x.contains(el))); if (S.view === 'step' && u >= 0) showUnit(u);
  if (S.view === 'skim' && el.closest('.off')) setView('read');
  settle(() => el.scrollIntoView({block: "start"})); el.classList.remove('flash'); void el.offsetWidth; el.classList.add('flash');
}
function onScroll() {
  const max = document.documentElement.scrollHeight - innerHeight; document.documentElement.style.setProperty('--sp', CUR && max > 40 ? Math.min(1, scrollY / max).toFixed(4) : 0);
  const links = $$('#nav .outline a'); if (!links.length) return; let on = null;
  links.forEach(a => { const el = document.getElementById(a.dataset.a); if (el && !el.closest('.off') && el.getBoundingClientRect().top < 140) on = a; });
  links.forEach(a => a === on ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
}
addEventListener('scroll', onScroll, {passive: true});
/* keep the reader's place when the level or the mode changes the length of the page */
let SEEN = null;
// interactives draw a frame or two after the page is built and push the text down, so a position is set again then
const settle = fn => { fn(); requestAnimationFrame(() => { fn(); requestAnimationFrame(() => { fn(); setTimeout(fn, 60); }); }); };
function keepPlace(fn) {
  const vis = $$('#main [id^="a-"]').filter(e => !e.closest('.off')), top = e => e.getBoundingClientRect().top, y0 = scrollY;
  let k = -1; vis.forEach((e, i) => { if (top(e) < 160) k = i; }); k = Math.max(k, 0); const y = vis[k] && top(vis[k]), ids = vis.slice(0, k + 1).map(e => e.id).reverse();
  SEEN = y0 > 80 ? ids[0] : null; fn(); SEEN = null;
  const el = ids.map(id => document.getElementById(id)).find(e => e && !e.closest('.off')); settle(() => el && y0 > 80 ? scrollBy(0, top(el) - y) : scrollTo(0, y0));
}

/* ---------- study modes for a chapter: read (everything), skim (the bones), step (one part at a time) ---------- */
const MODES = {read: [N('Read'), N('Everything in the chapter')], skim: [N('Skim'), N('Openings, key ideas, formulas and the summary')], step: [N('Step by step'), N('One part at a time')]};
S.view = MODES[store.get('view')] ? store.get('view') : 'read';
let UNITS_ = [], UNIT_I = store.get('parts', {}); // the part each chapter was left at
const canSpeak = 'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window;
function toolsBar() {
  const bar = h('div', {class: 'tools noprint'}, h('div', {class: 'seg', role: 'group', 'aria-label': T('Study mode')}, Object.entries(MODES).map(([k, [l, t]]) => h('button', {type: 'button', title: T(t), 'data-v': k, 'aria-pressed': String(k === S.view), onclick: () => { keepPlace(() => setView(k)); dropAnchor(); }}, T(l)))));
  if (canSpeak) bar.append(h('button', {type: 'button', class: 'btn sm', onclick: () => listen(), 'aria-label': T('Listen'), title: T('Read this page aloud'), html: ic('listen') + ' <span>' + T('Listen') + '</span>'}));
  bar.append(h('button', {type: 'button', class: 'btn sm', onclick: () => setFocus(true), 'aria-label': T('Focus'), html: ic('focus') + ' <span>' + T('Focus') + '</span>', title: T('Hide everything but the page (F)')}));
  return bar;
}
function setView(v) { S.view = v; store.set('view', v); hush(); $$('.tools [data-v]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === v))); applyView(); onScroll(); }
/* split the chapter into parts: opening, each section, each example, the summary, each exercise */
function chapterUnits(root) {
  const us = []; let join = false; const add = (el, fresh) => { if (fresh && !join || !us.length) us.push([]); us[us.length - 1].push(el); join = false; };
  Array.from(root.children).forEach(el => {
    if (el.matches('.tools,.lvl-narrow-host,.dock')) return;
    if (el.classList.contains('chap-body')) Array.from(el.children).forEach(c => add(c, c.tagName === 'H3'));
    else if (el.tagName === 'H2') { add(el, true); join = true; } else add(el, el.matches('.card,.summary-box'));
  });
  return us;
}
function applyView() {
  const root = $('#main').firstElementChild; UNITS_ = []; if (!root) return; $$('.dock', root).forEach(d => d.remove()); $$('.off', root).forEach(e => e.classList.remove('off'));
  document.body.classList.toggle('stepmode', !!CUR && S.view === 'step'); if (!CUR) return;
  if (S.view === 'skim') {
    let first = true;
    $$('.chap-body>*', root).forEach(el => { if (el.tagName === 'H3') { first = true; return; } const bones = el.matches(':has(>.callout:is(.key,.pattern,.trick,.mistake,.exam)),:has(>.mblock),:has(>.tw)'), text = first && !!el.querySelector(':scope>p'); if (text) first = false; if (!bones && !text) el.classList.add('off'); });
    $$(':scope>.card,:scope>h2', root).forEach(el => el.classList.add('off'));
  } else if (S.view === 'step') {
    UNITS_ = chapterUnits(root);
    const go = d => { const i = (UNIT_I[CUR] || 0) + d; if (i >= UNITS_.length) { const nx = TOPICS[TMAP[CUR].num]; if (nx) { UNIT_I[nx.id] = 0; location.hash = '#t-' + nx.id; } return; } if (i < 0) return; showUnit(i); dropAnchor(); scrollTo(0, 0); };
    root.append(h('div', {class: 'dock noprint', id: 'stepDock'}, h('button', {class: 'btn', type: 'button', id: 'stepBack', html: ic('back') + ' ' + T('Back'), onclick: () => go(-1)}), h('span', {class: 'where', 'aria-live': 'polite'}), h('button', {class: 'btn pri', type: 'button', id: 'stepNext', onclick: () => go(1)})));
    const seen = SEEN && document.getElementById(SEEN), at = seen ? UNITS_.findIndex(us => us.some(x => x.contains(seen))) : -1;
    showUnit(at >= 0 ? at : Math.min(UNIT_I[CUR] || 0, UNITS_.length - 1));
  }
}
// after a move by hand, a reload must open where the reader is, not at the section link used before
const dropAnchor = () => { try { if (CUR) history.replaceState(null, '', '#t-' + CUR); } catch (e) {} };
function showUnit(i) {
  UNIT_I[CUR] = i; store.set('parts', UNIT_I); hush(); UNITS_.forEach((us, k) => us.forEach(el => el.classList.toggle('off', k !== i)));
  const last = i === UNITS_.length - 1, nx = $('#stepNext'); $('#stepBack').disabled = !i; $('#stepDock .where').textContent = T('Part {0} of {1}', i + 1, UNITS_.length);
  nx.innerHTML = (last ? esc(T('Next {0}', unit)) : T('Next')) + ' ' + ic('fwd'); nx.disabled = last && !TOPICS[TMAP[CUR].num];
}

/* ---------- focus ---------- */
const exitFocus = h('button', {class: 'btn sm noprint', id: 'exitFocus', type: 'button', onclick: () => setFocus(false)}); document.body.append(exitFocus);
function setFocus(on) { keepPlace(() => document.body.classList.toggle('focus', on)); if (on) exitFocus.focus({preventScroll: true}); }

/* ---------- listen: the browser's own voices read the page; formulas are read in words ---------- */
let VOICE = null;
const RATES = [1, 1.25, 1.5, 0.8]; S.rate = RATES.includes(store.get('rate')) ? store.get('rate') : 1;
function spokenText(el) {
  const c = el.cloneNode(true); $$('.m', c).forEach(m => m.replaceWith(' ' + (m.getAttribute('title') || m.dataset.tex || '') + ' ')); $$('.cite,.mwords,.mpop,.tag,svg,button', c).forEach(x => x.remove());
  return c.textContent.replace(/\s+/g, ' ').trim();
}
function readable() {
  const sel = '.opener h1,.lead,.objectives li,.chap-body h3,.chap-body h4,.chap-body p,.chap-body li,.callout .ct,.chap-body .mblock,.summary-box li,.card.ex>p,.glance li,.glance h3';
  return $$(sel, $('#main')).filter(e => !e.parentElement.closest(sel) && !e.closest('.off,.code,.wmount,details:not([open])') && spokenText(e));
}
function hush() { if (!VOICE) return; const v = VOICE; VOICE = null; speechSynthesis.cancel(); if (v.at) v.at.classList.remove('reading'); v.bar.remove(); document.body.classList.remove('voiceon'); }
function listen() {
  hush(); const els = readable(); if (!els.length) return; let i = els.findIndex(e => e.getBoundingClientRect().bottom > 90); if (i < 0) i = 0;
  const b = (icon, label, fn) => h('button', {class: 'btn sm', type: 'button', 'aria-label': label, title: label, html: ic(icon), onclick: fn});
  const pp = b('pause', T('Pause'), () => { v.paused = !v.paused; if (v.paused) { v.run++; speechSynthesis.cancel(); } else say(); pp.innerHTML = ic(v.paused ? 'play' : 'pause'); pp.setAttribute('aria-label', T(v.paused ? N('Play') : N('Pause'))); pp.title = T(v.paused ? N('Play') : N('Pause')); });
  const rate = h('button', {class: 'btn sm', type: 'button', title: T('Reading speed'), onclick: () => { S.rate = RATES[(RATES.indexOf(S.rate) + 1) % RATES.length]; store.set('rate', S.rate); rate.textContent = S.rate + '×'; if (!v.paused) say(); }}, S.rate + '×');
  const move = d => { i = Math.max(0, Math.min(els.length - 1, i + d)); v.paused ? mark() : say(); };
  const v = VOICE = {run: 0, paused: false, at: null, bar: h('div', {class: 'dock noprint', id: 'voice', role: 'group', 'aria-label': T('Read aloud')}, b('back', T('Previous paragraph'), () => move(-1)), pp, b('fwd', T('Next paragraph'), () => move(1)), rate, b('stop', T('Stop'), hush))};
  const mark = () => { if (v.at) v.at.classList.remove('reading'); v.at = els[i]; v.at.classList.add('reading'); const r = v.at.getBoundingClientRect(); if (r.top < 80 || r.bottom > innerHeight - 120) v.at.scrollIntoView({block: 'center'}); };
  function say() {
    const run = ++v.run; speechSynthesis.cancel(); mark(); const u = new SpeechSynthesisUtterance(spokenText(els[i])); u.lang = LANG; u.rate = S.rate;
    u.onend = () => { if (VOICE !== v || run !== v.run) return; if (++i < els.length) say(); else hush(); };
    u.onerror = e => { if (VOICE === v && run === v.run && e.error !== 'interrupted' && e.error !== 'canceled') { hush(); toast(T('This browser could not read the page aloud ({0}). Check that a voice for this language is installed.', e.error)); } };
    speechSynthesis.speak(u);
  }
  document.body.append(v.bar); document.body.classList.add('voiceon'); say();
}
addEventListener('pagehide', () => { if (canSpeak) speechSynthesis.cancel(); });

/* ---------- search ---------- */
const plain = s => String(s == null ? '' : s).replace(/\[\^[^\]]*\]/g, '').replace(/\[\[([^\]|#]*)[^\]|]*(?:\|([^\]]*))?\]\]/g, (m, id, w) => w || (TMAP[id] ? TMAP[id].title : id)).replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/[*`$]/g, '').replace(/\s+/g, ' ').trim();
function searchIndex() {
  const out = []; TOPICS.forEach(t => {
    const base = '#t-' + t.id, put = (href, kind, text, w) => { text = plain(text); if (text) out.push({href, kind, text, low: text.toLowerCase(), t, w}); };
    put(base, UNIT, t.title + '. ' + (t.summary || ''), 3);
    const walk = bs => (bs || []).filter(showAt).forEach(b => { const to = base + '--' + anchorId(b);
      if (b.type === 'heading') put(to, T('Section'), b.text, 2); else put(to, T({callout: N('Note'), code: N('Code'), table: N('Table'), math: N('Formula'), widget: N('Interactive'), steps: N('Steps')}[b.type] || N('Text')), [b.title, pick(b), b.caption, b.label, b.code, (b.items || []).map(x => pick(x)).join('. '), [b.head || []].concat(b.rows || []).flat().join(' ')].filter(Boolean).join('. '), b.type === 'callout' ? 1.5 : 1);
      walk(b.blocks); });
    walk(t.blocks);
    if (F.examples) (t.examples || []).forEach(x => put(base + '--' + anchorId(x), T('Example'), (x.title || '') + '. ' + pick(x, 'problem'), 1.2));
    (t.keyPoints || []).forEach(k => put(base + '--summary', T('Summary'), k, 1.4));
    if (F.flashcards) (t.flashcards || []).forEach(c => put('#cards--' + t.id, T('Flashcard'), c.front, .8));
  }); return out;
}
function openSearch() {
  if ($('#modal-root').firstChild) return; const idx = searchIndex(), root = $('#modal-root'), back = document.activeElement; let sel = 0, hits = [];
  const close = () => { root.innerHTML = ''; if (back && back.focus) back.focus({preventScroll: true}); };
  const inp = h('input', {type: 'text', placeholder: T('Search this book'), 'aria-label': T('Search this book'), role: 'combobox', 'aria-expanded': 'true', 'aria-controls': 'hits', autocomplete: 'off'}), list = h('ul', {id: 'hits', role: 'listbox'});
  const paint = () => $$('a', list).forEach((a, k) => { a.setAttribute('aria-selected', String(k === sel)); if (k === sel) { a.scrollIntoView({block: 'nearest'}); inp.setAttribute('aria-activedescendant', a.id); } });
  const go = href => { close(); if (location.hash === href) render(false); else location.hash = href; };
  const run = () => {
    const words = inp.value.toLowerCase().split(/\s+/).filter(Boolean); sel = 0;
    hits = !words.length ? [] : idx.filter(x => words.every(w => x.low.includes(w))).map(x => ({x, s: x.w + (words.some(w => new RegExp('(^|\\W)' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).test(x.low)) ? 1 : 0)})).sort((a, b) => b.s - a.s).slice(0, 30).map(z => z.x);
    const snip = x => { const at = Math.max(0, x.low.indexOf(words[0]) - 40), s = (at ? '…' : '') + x.text.slice(at, at + 150) + (x.text.length > at + 150 ? '…' : ''); let o = esc(s); words.forEach(w => { const e = esc(w).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); o = o.split(/(<mark>.*?<\/mark>|&[a-z#0-9]+;)/).map((p, k) => k % 2 ? p : p.replace(new RegExp(e, 'gi'), m => '<mark>' + m + '</mark>')).join(''); }); return o; };
    list.innerHTML = hits.map((x, k) => '<li role="presentation"><a role="option" id="hit' + k + '" href="' + esc(x.href) + '">' + snip(x) + '<small>' + esc(T('{0} in {1}', x.kind, x.t.num + '. ' + x.t.title)) + '</small></a></li>').join('') || (words.length ? '<li class="muted" style="padding:9px 12px">' + T('No match at this level. Try one word, or switch the level.') + '</li>' : ''); paint();
  };
  inp.addEventListener('input', run);
  inp.addEventListener('keydown', e => { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (hits.length) { sel = (sel + (e.key === 'ArrowDown' ? 1 : hits.length - 1)) % hits.length; paint(); } } else if (e.key === 'Enter' && hits[sel]) go(hits[sel].href); });
  list.addEventListener('click', e => { const a = e.target.closest('a'); if (a) { e.preventDefault(); go(a.getAttribute('href')); } });
  const bg = h('div', {class: 'mb', onclick: e => { if (e.target === bg) close(); }, onkeydown: e => { if (e.key === 'Escape') { e.stopPropagation(); close(); } }}, h('div', {class: 'md find', role: 'dialog', 'aria-modal': 'true', 'aria-label': T('Search')}, inp, list));
  root.replaceChildren(bg); inp.focus();
}

/* ---------- save as PDF: one chapter or the whole book on one page, printed by the browser ---------- */
let PRINT_EX = true; // exercises and answers included
const exerciseHTML = (q, i) => '<div class="card q"><div class="qt"><b>' + QN(i + 1) + '.</b> ' + qText(q) + '</div>' + (q.options ? '<ul class="popts">' + q.options.map((o, k) => '<li><b>' + LET[k] + '</b><span>' + mdi(o) + '</span></li>').join('') + '</ul>' + (q.type === 'multi' ? '<p class="small muted">' + T('Select all that apply.') + '</p>' : '') : '<div class="pline' + (q.type === 'short' ? ' long' : '') + '">' + (q.unit ? esc(q.unit) : '') + '</div>') + '</div>';
const answerHTML = (q, i) => '<div class="pans"><b>' + QN(i + 1) + '</b><div>' + md(answerText(q)) + (q.points ? '<ul>' + q.points.map(p => '<li>' + mdi(p) + '</li>').join('') + '</ul>' : '') + (q.why ? '<p><b>' + T('Why:') + '</b> ' + mdi(q.why) + '</p>' : '') + (q.solution ? stepsHTML(q.solution) : '') + (q.note ? '<p><b>' + T('Careful:') + '</b> ' + mdi(q.note) + '</p>' : '') + '</div></div>';
function viewPrint(id) {
  const m = BOOK.meta || {}, one = TMAP[id], ts = one ? [one] : TOPICS, quiz = t => F.quizzes ? t.quiz || [] : [], hasEx = ts.some(t => quiz(t).length), ex = hasEx && PRINT_EX;
  const doc = h('div', {class: 'printdoc'}); let x = one ? '' : titleHTML() + (m.intro ? '<div class="blk">' + md(pick(m.intro, 'text')) + '</div>' : '') + '<h2>' + T('Contents') + '</h2><ol class="toc">' + TOPICS.map(t => '<li><a href="#t-' + t.id + '"><span class="tn">' + t.num + '</span><b>' + esc(t.title) + '</b></a></li>').join('') + '</ol>';
  ts.forEach(t => { CUR = t.id; // links inside the chapter are worded as "this chapter"
    x += '<section class="pchap" id="t-' + t.id + '">' + (one ? '<p class="small muted">' + esc(m.title || '') + '</p>' : '') + chapterHTML(t) + (ex && quiz(t).length ? '<h2 id="a-quiz">' + T('Exercises') + '</h2>' + quiz(t).map(exerciseHTML).join('') : '') + '</section>'; });
  if (ex) x += '<section class="psec"><h1>' + T('Answers') + '</h1>' + ts.filter(t => quiz(t).length).map(t => { CUR = t.id; return (one ? '' : '<h2>' + esc(t.num + '. ' + t.title) + '</h2>') + quiz(t).map(answerHTML).join(''); }).join('') + '</section>';
  CUR = null; doc.innerHTML = x;
  // the ids the links point at, so that they work inside the PDF. shortcut: drawings in two chapters that reuse one svg id share the first one's marker or gradient; prefix the ids when that shows
  $$('.pchap', doc).forEach(s => $$('[id^="a-"]', s).forEach(e => { if (!e.closest('svg')) e.id = s.id + '--' + e.id.slice(2); }));
  $$('details.sol', doc).forEach(d => d.replaceWith(h('div', {class: 'sol'}, h('b', {}, T('Solution')), d.lastElementChild))); $$('details', doc).forEach(d => { d.open = true; });
  // a line that only announces what follows ("Then:", a bold subtitle, one line under a title) stays with it across a page break
  $$('p', doc).forEach(e => { const t = e.textContent.trim(), b = e.firstElementChild, up = e.previousElementSibling || e.parentElement.previousElementSibling; if (/:$/.test(t) || (t.length < 100 && up && /^H[2-4]$/.test(up.tagName)) || (b && /^(B|STRONG)$/.test(b.tagName) && b.textContent.trim() === t)) e.classList.add('leadin'); });
  const cited = new Set($$('a.cite', doc).map(a => a.getAttribute('href')));
  if (F.citations && (one ? cited.size : SOURCES.length)) {
    const src = viewSources(); src.className = 'psec'; $$(':scope>ol>li', src).forEach((li, k) => { li.value = k + 1; li.id = 'sources--' + SOURCES[k].id; if (one && !cited.has('#' + li.id)) li.remove(); }); doc.append(src);
  } else if (m.disclaimer) doc.append(h('p', {class: 'small muted', html: mdi(m.disclaimer)}));
  const sel = h('select', {'aria-label': T('What to save'), onchange: () => { location.hash = '#print' + (sel.value ? '--' + sel.value : ''); }}, h('option', {value: ''}, T('Whole book')), TOPICS.map(t => h('option', {value: t.id, selected: t === one}, t.num + '. ' + t.title)));
  return h('div', {}, h('div', {class: 'card noprint'}, h('h1', {style: 'margin-top:0'}, T('Save as PDF')),
    h('p', {}, T(FRAMED ? N('To save a PDF, open the book in its own browser tab.') : N('Choose what to include. In the print window, pick “Save as PDF” as the printer. The PDF uses the look, the level and the language chosen now.'))),
    h('div', {class: 'lvl-narrow lvl-narrow-host', style: 'margin:6px 0 10px'}, levelSeg()),
    h('div', {class: 'row'}, h('div', {style: 'flex:1 1 220px;max-width:340px'}, sel), hasEx ? h('label', {class: 'row small'}, h('input', {type: 'checkbox', checked: PRINT_EX, onchange: e => { PRINT_EX = e.target.checked; rerender(); }}), T('Exercises, with answers at the end')) : null,
      FRAMED ? null : h('button', {class: 'btn pri', type: 'button', id: 'pdfBtn', html: ic('print') + ' ' + T('Save as PDF'), onclick: () => document.fonts.ready.then(() => window.print())}))), doc);
}

/* ---------- progress backup: move between devices, or hand it to the tutor (study_state.py import) ---------- */
const PKEYS = ['done', 'qstats', 'cards', 'tests', 'last'], BACKUP = 'study-book-progress';
function toast(msg) { const t = h('div', {class: "toast noprint", role: 'status'}, msg); document.body.append(t); setTimeout(() => t.remove(), 5000); }
function saveBackup() {
  const data = {format: BACKUP, version: 1, book: slug, saved: new Date().toISOString()}; PKEYS.forEach(k => { const v = store.get(k, null); if (v != null) data[k] = v; });
  const a = h('a', {href: URL.createObjectURL(new Blob([JSON.stringify(data, null, 1)], {type: 'application/json'})), download: slug + '-progress.json'}); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const isObj = x => !!x && typeof x === 'object' && !Array.isArray(x);
async function restoreBackup(file) {
  let d; try { d = JSON.parse(await file.text()); } catch (e) { d = null; }
  if (!isObj(d) || d.format !== BACKUP) return toast(T('That file is not a study book progress file.'));
  if (d.book !== slug) return toast(T('That progress belongs to another book ({0}).', String(d.book).slice(0, 40)));
  const good = {done: v => Array.isArray(v) && v.every(x => typeof x === 'string'), qstats: v => isObj(v) && Object.values(v).every(isObj), cards: v => isObj(v) && Object.values(v).every(c => isObj(c) && Number.isFinite(c.box) && Number.isFinite(c.due)), tests: Array.isArray, last: v => typeof v === 'string'};
  if (PKEYS.some(k => d[k] != null && !good[k](d[k]))) return toast(T('That progress file is damaged. Nothing was changed.'));
  if (!await modal(T('Replace your progress?'), '<p>' + T('Progress in this browser is replaced by the file saved on {0}.', esc(String(d.saved || '').slice(0, 10))) + '</p>', [{label: T('Cancel'), value: false}, {label: T('Replace'), value: true, pri: true}])) return;
  PKEYS.forEach(k => d[k] == null ? store.del(k) : store.set(k, d[k])); S.done = new Set(d.done || []); S.qstats = d.qstats || {}; S.cards = d.cards || {}; S.last = d.last || null; rerender(); toast(T('Progress restored.'));
}
function backupRow() {
  const f = h('input', {type: 'file', accept: '.json,application/json', hidden: true, onchange: () => { if (f.files[0]) restoreBackup(f.files[0]); $('#pop-root').innerHTML = ''; }});
  return [h('button', {class: 'btn sm', type: 'button', onclick: saveBackup}, T('Save to a file')), h('button', {class: 'btn sm', type: 'button', onclick: () => f.click()}, T('Restore')), f];
}

/* ---------- keyboard ---------- */
const showKeys = () => modal(T('Keyboard shortcuts'), '<dl class="keys">' + [['/', N('Search the book')], ['F', N('Focus mode on or off')], ['← →', N('Previous or next part, in Step by step')], [N('Space'), N('Flip a flashcard')], ['1 – 4', N('Grade a flashcard: again, hard, good, easy')], ['Esc', N('Close, stop reading, leave focus')]].filter(([, d]) => F.flashcards || !/flashcard/.test(d)).map(([k, d]) => '<dt><kbd>' + T(k) + '</kbd></dt><dd>' + T(d) + '</dd>').join('') + '</dl>');
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') { if ($('#modal-root').firstChild) return; if ($('#pop-root').firstChild) { $('#pop-root').innerHTML = ''; $('#setBtn').setAttribute('aria-expanded', 'false'); $('#setBtn').focus(); } else if (VOICE) hush(); else if (document.body.classList.contains('focus')) setFocus(false); else closeNav(); return; }
  if (e.ctrlKey || e.metaKey || e.altKey || $('#modal-root').firstChild || e.target.closest('input,textarea,select,[contenteditable]')) return;
  const k = e.key;
  if (k === '/') { e.preventDefault(); openSearch(); } else if (k === '?') showKeys(); else if (k === 'f' || k === 'F') setFocus(!document.body.classList.contains('focus'));
  else if ((k === 'ArrowRight' || k === 'ArrowLeft') && CUR && S.view === 'step' && !e.target.closest('.wmount,[role=slider]')) { const b = $((k === 'ArrowRight') !== (document.documentElement.dir === 'rtl') ? '#stepNext' : '#stepBack'); if (b && !b.disabled) b.click(); }
  else if (ROUTE[0] === 'cards') { const g = $('.fcbtns'); if (k === ' ' && !e.target.closest('button,a,.fcin')) { const c = $('.fcin'); if (c) { e.preventDefault(); c.click(); } } else if (/^[1-4]$/.test(k) && g && !g.hidden) $$('[data-g]', g)[k - 1].click(); }
});
