#!/usr/bin/env python3
"""Smoke-test a built study book in a headless browser (needs Playwright).

Usage:
  python check_book.py path/to/index.html [--shots DIR] [--quick] [--browser PATH]

Opens every page (home, each topic at every level, flashcards, practice, test, glance sheet,
patterns, sources, the page for saving as PDF) at a desktop and a phone size and reports:
  - JavaScript errors and console errors
  - interactives that failed to load, and stepper input errors
  - pages wider than the phone screen (sideways scrolling)
  - diagram text that shrinks below 11px on a phone
  - text with too little contrast, in every look, light and dark (desktop pass)
  - math that did not render (only when KaTeX could load)
It also starts a test, answers a question, submits, and checks the results page. Then it tries
every look with every study mode (step by step, skim, focus, search) in the first chapter, and
switches quizzes, tests and flashcards off and on again. Last it saves the PDF (A4 and Letter, every
look) and reports pages that end with a title or a scrap of what goes on overleaf.
A book in several languages is checked again in each of them (one look), and texts that did not change with
the language are reported.
With --shots it saves screenshots so you can look at them with an image viewer.
Exit code 1 if anything is broken.
"""
import argparse, concurrent.futures, json, os, pathlib, re, shutil, sys, zlib

from build import LOOKS

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print('Playwright is not installed: pip install playwright && playwright install chromium')
    sys.exit(2)


# in the first chapter: steps show one part each and reach the last, skim hides text, search opens a result, Esc leaves focus
MODES = '''async () => {
  const out = [], $ = s => document.querySelector(s), wait = () => new Promise(r => setTimeout(r, 60));
  const key = k => document.body.dispatchEvent(new KeyboardEvent('keydown', {key: k, bubbles: true}));
  const mode = v => $('.tools [data-v=' + v + ']').click(), size = () => $('main').innerText.length, part = () => $('#stepDock .where').textContent.match(/\\d+/g).map(Number).sort((a, b) => a - b);
  mode('read'); const all = size();
  mode('step'); const n = part()[1];
  while (!$('#stepBack').disabled) $('#stepBack').click();
  for (let i = 1; i <= n; i++) {
    if (part()[0] !== i) { out.push('step by step is stuck before part ' + i); break; }
    if (n > 1 && size() >= all) out.push('step by step: part ' + i + ' shows the whole chapter');
    if (i < n) key(document.dir === 'rtl' ? 'ArrowLeft' : 'ArrowRight');
  }
  mode('skim'); if (size() > all) out.push('skim shows more than the chapter');
  mode('read'); if ($('.off') || size() !== all) out.push('Read does not bring everything back');
  key('f'); if (getComputedStyle($('.top')).display !== 'none') out.push('focus mode does not start');
  key('Escape'); if (document.body.classList.contains('focus')) out.push('Esc does not leave focus mode');
  key('/'); const q = $('.find input'); q.value = StudyBook.book.topics[0].title.split(' ')[0]; q.dispatchEvent(new Event('input'));
  if (!$('.find li a')) out.push('search does not find the first chapter by its title');
  else { q.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); await wait(); if ($('.find')) out.push('search does not close'); }
  return out; }'''


# with the switch in Settings off, no page offers a quiz, a test or a card, and an old link to one opens the home page
PRACTICE = '''async () => {
  const out = [], $ = s => document.querySelector(s), wait = () => new Promise(r => setTimeout(r, 120)), has = 'a[href^="#cards"],a[href="#practice"],a[href="#test"],.card.q';
  const set = on => { $('#setBtn').click(); const b = $('#practiceSeg button:' + (on ? 'first' : 'last') + '-child'); if (b) b.click(); $('#setBtn').click(); return b; };
  if (!set(false)) return out;
  for (const r of ['t-' + StudyBook.book.topics[0].id, 'cards', 'practice', 'test', 'print', 'home']) { location.hash = r; await wait(); if ($(has)) out.push('quizzes switched off, but #' + r + ' still shows ' + $(has).outerHTML.slice(0, 80)); }
  set(true); if (!$(has)) out.push('quizzes do not come back when switched on');
  return out; }'''


# text on its nearest background colour, in every look and theme; labels drawn on a border (.fcf .side) cannot be judged this way
CONTRAST = '''looks => {
  const c = document.createElement('canvas').getContext('2d', {willReadFrequently: true}), root = document.documentElement, was = [root.dataset.look, root.dataset.theme], out = {};
  const rgba = s => { c.clearRect(0, 0, 1, 1); c.fillStyle = s; c.fillRect(0, 0, 1, 1); const d = c.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const lum = a => { const f = v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; return .2126 * f(a[0]) + .7152 * f(a[1]) + .0722 * f(a[2]); };
  const over = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const still = document.createElement('style'); still.textContent = '*{transition:none!important}'; document.head.append(still);
  const texts = new Set(), w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) if (w.currentNode.data.trim()) texts.add(w.currentNode.parentElement);
  for (const look of looks) for (const theme of ['light', 'dark']) {
    root.dataset.look = look; root.dataset.theme = theme;
    for (const e of texts) {
      const st = getComputedStyle(e), r = e.getBoundingClientRect();
      if (!r.width || st.visibility === 'hidden' || e.closest('svg,.katex,:disabled,.fcf .side')) continue;
      let faded = false, bg = [255, 255, 255, 1]; const layers = [];
      for (let p = e; p; p = p.parentElement) { const s = getComputedStyle(p), b = rgba(s.backgroundColor); faded = faded || +s.opacity < 1; if (b[3]) layers.push(b); if (b[3] === 1) break; }
      if (faded) continue;
      layers.reverse().forEach(b => { bg = over(b, bg); });
      const a = lum(over(rgba(st.color), bg)), b = lum(bg), k = (Math.max(a, b) + .05) / (Math.min(a, b) + .05), px = parseFloat(st.fontSize);
      if (k < (px >= 24 || px >= 18.66 && +st.fontWeight >= 700 ? 3 : 4.5)) out[look + ' ' + theme + ': hard to read (' + k.toFixed(1) + ':1): ' + e.tagName.toLowerCase() + ' "' + e.textContent.trim().slice(0, 40) + '"'] = 1;
    }
  }
  [root.dataset.look, root.dataset.theme] = was; still.remove(); return Object.keys(out); }'''


# where every block of the PDF page starts and ends: links to ids make Chrome write their page and height into the PDF
BLOCKS = '''() => {
  const doc = document.querySelector('.printdoc'), own = new Map(), w = document.createTreeWalker(doc, NodeFilter.SHOW_TEXT), out = [], links = document.createElement('div');
  links.style.cssText = 'position:absolute;top:0;left:0;height:0;overflow:hidden';
  const link = (e, id) => { e.id = id; const a = document.createElement('a'); a.href = '#' + id; a.textContent = '.'; links.append(a); };
  for (let n; n = w.nextNode();) {
    let e = n.parentElement; if (!n.data.trim() || e.closest('svg,script,style,.katex')) continue;
    while (getComputedStyle(e).display.startsWith('inline')) e = e.parentElement;
    if (e.getClientRects().length) own.set(e, (own.get(e) || []).concat(n));
  }
  doc.querySelectorAll('.mblock, svg, img, canvas').forEach(e => { if (!e.parentElement.closest('.mblock, svg') && e.getBoundingClientRect().height > 40) own.set(e, []); });
  Array.from(own).sort((a, b) => a[0].compareDocumentPosition(b[0]) & 4 ? -1 : 1).forEach(([e, ns], i) => {
    const cs = getComputedStyle(e), last = ns[ns.length - 1], math = Array.from(e.querySelectorAll('.katex')).pop(), text = ns.map(n => n.data).join(' ').trim(), sec = e.closest('.pchap, .psec');
    out.push({text: text.slice(0, 60) || e.tagName.toLowerCase(), lh: parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.3, h: ns.length ? 0 : e.getBoundingClientRect().height,
      title: !!e.closest('h1, h2, h3, h4, summary, .exh, .box-h, .ct, .wtitle, .sol>b, .cbar, thead'), box: !!e.closest('.ct, .box-h, .cbar, thead'), leadin: /^(P|LI)$/.test(e.tagName) && /[:：]$/.test(text) && !(math && last.compareDocumentPosition(math) & 4),
      section: Array.from(doc.querySelectorAll('.pchap, .psec')).indexOf(sec)});
    link(e, 'zz-a' + i);
    const at = last ? last.data.trimEnd().lastIndexOf(' ') + 1 : 0;
    if ((at || ns.length > 1) && !/flex|grid/.test(cs.display)) { const m = document.createElement('sb-m'), n = at ? last.splitText(at) : last; n.before(m); m.append(n); link(m, 'zz-b' + i); }
  });
  doc.append(links); return out; }'''


def page_ends(blocks, pdf):
    '''Pages of the PDF that end with a title, a line announcing what follows, or a scrap of a block that goes on.'''
    objs = sorted(int(x) for x in re.findall(rb'(\d+) 0 obj\n<</Type /Page\n', pdf))
    top = float(re.search(rb'/MediaBox \[0 0 [\d.]+ ([\d.]+)\]', pdf)[1])
    c = re.search(rb'\n' + re.search(rb'/Contents (\d+) 0 R', pdf)[1] + rb' 0 obj\n.*?stream\r?\n', pdf, re.S).end()
    a, b = re.findall(rb'([\d.]+) 0 0 -?[\d.]+ [\d.]+ [\d.]+ cm', zlib.decompressobj().decompress(pdf[c:]))[:2]
    full = (top - 34 * 72 / 25.4) / float(a) / float(b)  # px on one page without the @page margins of looks.css (34 mm); Chrome shrinks the whole book when something is too wide
    at = {}
    for name, obj, y in re.findall(rb'/zz-(\w\d+) \[(\d+) 0 R /XYZ [-\d.]+ ([-\d.]+) 0\]', pdf):
        page, y = objs.index(int(obj)), (top - float(y)) / .75
        at[name.decode()] = (page + 1, 0) if y > full - 6 else (page, y)  # the first thing on a page is noted at the end of the page before
    on, out = {}, []
    for i, b in enumerate(blocks):
        if f'a{i}' in at:
            b['start'], b['end'] = at[f'a{i}'], at.get(f'b{i}', at[f'a{i}'])
            on.setdefault(b['start'][0], []).append(b)
    for p in sorted(on):
        last, after = on[p][-1], on.get(p + 1)
        goes_on = last['end'][0] > p
        if not goes_on and (not after or after[0]['section'] != last['section']):
            continue  # a chapter ends here
        bottom = full if goes_on else last['end'][1] + max(last['lh'], last['h'])
        title = next((b for b in reversed(on[p]) if b['title'] and not b['box']), None)
        why = ('a title' if last['title'] else 'a line that announces what follows' if last['leadin'] and not goes_on else
               'one line of a longer text' if goes_on and full - last['start'][1] < 1.9 * last['lh'] else
               'a title and a scrap of its text' if title and not (after and after[0]['title']) and bottom - title['start'][1] - title['lh'] < 1.9 * last['lh'] else '')
        if why:
            out.append(f'page {p + 1} ends with {why}: "{(title if "title" in why else last)["text"]}"')
    if not at:
        out.append('could not read the page positions from the PDF')
    return out


# the texts on the page, without code, formulas, names of sources and the list of languages
SAID = '''() => {
  const out = new Set(), add = s => { s = (s || '').trim(); if (s) out.add(s); }, w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const skip = 'script,style,code,pre,.code,.stp-code,.katex,.m,.mblock,#langBox,[id^=src-] b';
  while (w.nextNode()) { const e = w.currentNode.parentElement; if (!e.closest(skip)) add(w.currentNode.data); }
  document.querySelectorAll('[aria-label],[placeholder],[title]').forEach(e => { if (!e.closest(skip)) ['aria-label', 'placeholder', 'title'].forEach(a => add(e.getAttribute(a))); });
  StudyBook.book.sources?.forEach(s => [s.title, s.author].forEach(x => out.forEach(t => { if (x && t.includes(x)) out.delete(t); })));
  return Array.from(out); }'''


def unchanged(texts, base, lang):
    '''Texts that read the same in both languages; one word may be the same by chance, except in the test language of translate.py.'''
    return [t for t in texts if t in base and not re.fullmatch('[IVXLC]+', t) and len(re.findall(r'[^\W\d_]{3,}', t)) >= (1 if lang == 'qps' else 3)]


def choose(page, lang):
    if lang:
        page.select_option('#langSel', lang, force=True)


def check_pdf(br, url, looks, papers, lang=None):
    out = []
    for look in looks:
        page = br.new_page()
        page.goto(url + '#home')
        choose(page, lang)
        if look:
            page.evaluate("l => { document.querySelector('#setBtn').click(); document.querySelector('.looks [data-k=' + l + ']').click(); }", look)
        page.goto(url + '#print')
        page.wait_for_timeout(600)
        page.emulate_media(media='print')
        page.evaluate('() => document.fonts.ready')
        blocks = page.evaluate(BLOCKS)
        for paper in papers:
            out += [f'[PDF {paper}{" " + lang if lang else ""}] look {look or "of the book"}: {b}' for b in page_ends([dict(b) for b in blocks], page.pdf(format=paper, print_background=True))]
        page.close()
    return out


def launch(p, exe=None):
    if exe:
        return p.chromium.launch(executable_path=exe)
    try:
        return p.chromium.launch()
    except Exception:
        for exe in ('google-chrome', 'chromium', 'chromium-browser', 'chrome'):
            path = shutil.which(exe)
            if path:
                return p.chromium.launch(executable_path=path)
        raise


SIZES = {'desktop': {'width': 1280, 'height': 900}, 'phone': {'width': 390, 'height': 844}}


def check_pages(url, exe, lang, size, quick, shots):
    """Every page in one language at one screen size: (problems, whether KaTeX loaded)."""
    problems, label = [], f'{size} {lang}' if lang else size
    with sync_playwright() as p:
        br = launch(p, exe)
        ctx = br.new_context(viewport=SIZES[size], device_scale_factor=1)
        page = ctx.new_page()
        logs = []
        page.on('pageerror', lambda e: logs.append('JS error: ' + str(e)))
        page.on('console', lambda m: logs.append('console: ' + m.text) if m.type == 'error' and 'katex' not in m.text.lower() and 'ERR_' not in m.text else None)
        page.goto(url + '#home')
        page.wait_for_timeout(600)
        choose(page, lang)
        base = page.evaluate('() => document.querySelector("#langSel").options[0].value')
        info = page.evaluate('() => ({topics: (StudyBook.book.topics||[]).map(t=>t.id), levels: Array.from(document.querySelectorAll("#lvlWide button")).length, katex: !!window.katex})')
        routes = ['#home'] + ['#t-' + t for t in info['topics']] + ['#cards', '#practice', '#test', '#glance', '#patterns', '#sources', '#print']
        if quick:
            routes = routes[:3] + routes[-7:]
        nlev = max(1, info['levels'])
        for r in routes:
            levels = range(nlev) if r.startswith('#t-') and not quick else [0]
            for li in levels:
                logs.clear()
                page.goto(url + r)
                if nlev > 1:
                    page.evaluate(f'() => {{ const b = document.querySelectorAll("#lvlWide button")[{li}]; if (b && b.getAttribute("aria-pressed") !== "true") b.click(); }}')
                page.wait_for_timeout(350)
                where = f'[{label}] {r}' + (f' level {li + 1}' if r.startswith('#t-') and nlev > 1 else '')
                bad = page.evaluate('''() => {
                    const out = [];
                    document.querySelectorAll('.wfail').forEach(e => out.push(e.textContent.trim().slice(0, 160)));
                    document.querySelectorAll('.werr').forEach(e => { if (e.textContent.trim()) out.push('Interactive input error: ' + e.textContent.trim()); });
                    if (document.documentElement.scrollWidth > innerWidth + 2) {
                      let worst = null; document.querySelectorAll('main *').forEach(el => { const b = el.getBoundingClientRect(), r = document.dir === 'rtl' ? innerWidth - b.left : b.right; if (r > innerWidth + 2 && (!worst || r > worst.r)) { let p = el.parentElement, scroll = false; while (p) { const s = getComputedStyle(p).overflowX; if (s === 'auto' || s === 'scroll' || s === 'hidden') { scroll = true; break; } p = p.parentElement; } if (!scroll) worst = {r, d: el.tagName + '.' + el.className}; } });
                      if (worst) out.push('Page is wider than the screen (' + document.documentElement.scrollWidth + 'px); widest element: ' + worst.d);
                    }
                    if (innerWidth < 500) { let n = 0, min = 99; document.querySelectorAll('main svg text').forEach(e => { const sv = e.ownerSVGElement, vb = sv.viewBox && sv.viewBox.baseVal, w = sv.getBoundingClientRect().width; if (!w || !e.getBBox().width) return; const px = parseFloat(getComputedStyle(e).fontSize) * (vb && vb.width ? w / vb.width : 1); if (px < 11) { n++; min = Math.min(min, px); } }); if (n) out.push(n + ' diagram label(s) are smaller than 11px on a phone (smallest ' + min.toFixed(1) + 'px). Redesign the diagram for a 340px width or stack it vertically on narrow screens.'); }
                    document.querySelectorAll('.map svg, .vgraph').forEach(s => { const boxes = Array.from(s.querySelectorAll('rect'), e => e.getBBox()); let hit = 0;
                      s.querySelectorAll('.edge, .ed').forEach(p => { for (let i = 0, n = p.getTotalLength(); i < n; i += 4) { const q = p.getPointAtLength(i); if (boxes.some(b => q.x > b.x + 4 && q.x < b.x + b.width - 4 && q.y > b.y + 4 && q.y < b.y + b.height - 4)) { hit++; break; } } });
                      if (hit) out.push(hit + ' arrow(s) in "' + s.getAttribute('aria-label') + '" run through a box'); });
                    if (window.katex) { const raw = document.querySelectorAll('.m.raw').length; if (raw) out.push(raw + ' formula(s) failed to render; check the TeX'); }
                    return out; }''')
                if size == 'desktop' and not lang:
                    bad += page.evaluate(CONTRAST, list(LOOKS))
                if size == 'desktop' and lang:
                    texts = page.evaluate(SAID)
                    choose(page, base)
                    bad += [f'not translated: "{t[:100]}"' for t in unchanged(texts, page.evaluate(SAID), lang)]
                    choose(page, lang)
                for b in bad + logs:
                    problems.append(f'{where}: {b}')
                if shots and (li == 0 or size == 'phone'):
                    name = re.sub(r'[^a-z0-9]+', '-', (label + r + str(li)).lower()).strip('-')
                    page.screenshot(path=os.path.join(shots, name + '.png'), full_page=True)
        # test flow
        logs.clear()
        page.goto(url + '#test')
        page.wait_for_timeout(300)
        if page.locator('#startT').count():
            page.click('#startT')
            page.wait_for_timeout(300)
            opt = page.locator('.ans .opt').first
            if opt.count():
                opt.click()
            else:
                inp = page.locator('.ans input, .ans textarea').first
                if inp.count():
                    inp.fill('1')
            page.click('#subT')
            page.wait_for_timeout(200)
            page.locator('#modal-root .btn.pri').click()
            page.wait_for_timeout(400)
            if not page.locator('main .score').count():
                problems.append(f'[{label}] test mode: results page did not appear')
            if shots:
                page.screenshot(path=os.path.join(shots, f'{label}-test-results.png'.replace(' ', '-')), full_page=True)
        for b in logs:
            problems.append(f'[{label}] test mode: {b}')
        for look in (LOOKS[:1] if lang else LOOKS) if info['topics'] else ():
            logs.clear()
            page.goto(url + '#t-' + info['topics'][0])
            page.evaluate("l => { const b = document.querySelector('#setBtn'); b.click(); document.querySelector('.looks [data-k=' + l + ']').click(); b.click(); }", look)
            page.wait_for_timeout(250)
            wide = page.evaluate('() => document.documentElement.scrollWidth > innerWidth + 2')
            for b in (['page is wider than the screen'] if wide else []) + page.evaluate(MODES) + logs:
                problems.append(f'[{label}] look {look}: {b}')
        if info['topics']:
            problems += [f'[{label}] {b}' for b in page.evaluate(PRACTICE)]
        ctx.close()
        br.close()
    return problems, info['katex']


def check_print(url, exe, look, lang, papers):
    with sync_playwright() as p:
        br = launch(p, exe)
        out = check_pdf(br, url, [look], papers, lang)
        br.close()
    return out, True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('html')
    ap.add_argument('--shots', help='folder for screenshots')
    ap.add_argument('--quick', action='store_true', help='only the simple level and fewer pages')
    ap.add_argument('--browser', help='path of the Chrome or Chromium to use')
    a = ap.parse_args()
    if not os.path.isfile(a.html):
        print(f'No file at {a.html}. Build the book first: python build.py BOOK_DIR')
        sys.exit(2)
    url = pathlib.Path(a.html).resolve().as_uri()  # file:///E:/... on Windows, file:///home/... elsewhere
    if a.shots:
        os.makedirs(a.shots, exist_ok=True)
    with open(a.html, encoding='utf-8') as f:
        langs = re.search(r'<script id="lang-data" type="application/json">(.*?)</script>', f.read(), re.S)
    others = list(json.loads(langs[1]))[1:] if langs else []
    jobs = [(check_pages, url, a.browser, lang, size, a.quick, a.shots) for lang in [None] + others for size in SIZES]
    jobs += [(check_print, url, a.browser, look, None, ['A4'] if a.quick else ['A4', 'Letter']) for look in ([None] if a.quick else LOOKS)]
    jobs += [(check_print, url, a.browser, None, lang, ['A4']) for lang in others]
    with concurrent.futures.ProcessPoolExecutor(max(1, min(6, (os.cpu_count() or 2) // 2))) as pool:
        done = [x.result() for x in [pool.submit(*j) for j in jobs]]
    problems = [x for found, _ in done for x in found]
    if not all(katex for _, katex in done):
        print('Note: KaTeX did not load (no internet here?), so math was shown as plain TeX. Build with --offline to check math rendering.')
    if problems:
        print(f'{len(problems)} problem(s):')
        for x in dict.fromkeys(problems):
            print(' -', x)
        sys.exit(1)
    print(f'All pages OK at desktop and phone sizes{", also in " + ", ".join(others) if others else ""}.')


if __name__ == '__main__':
    main()
