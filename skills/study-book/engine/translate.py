#!/usr/bin/env python3
"""Languages of a study book: the engine's own texts (buttons, labels) and translated copies of the content.

Usage:
  python translate.py todo BOOK_DIR LANG              write the texts that still need a translation to BOOK_DIR/lang/LANG.todo/
  python translate.py add BOOK_DIR LANG               check the translations written there and put them into BOOK_DIR/lang/LANG.json
  python translate.py pseudo BOOK_DIR                 write the test language qps (every word gets accents); check_book.py then
                                                      reports each text that no translation could reach
  python translate.py recover INDEX.html BOOK_DIR     get the lang/*.json files back from a built book

LANG is a language tag such as de, fr, ar or pt-BR. todo writes one file per part (ui, widgets, book, each topic):
{"1": "text", ...}. For growth-rates.json write growth-rates.out.json next to it: {"1": "translation", ...}.

lang/LANG.json maps every original text to its translation. A text that changes in the book is a new text, so an
old translation can never stay on a changed sentence. The engine's texts are ready in engine/lang/ for some languages;
for the others they are part of the list. Run it for the book's own language when the engine has no texts for that one.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = re.compile(r'[a-z]{2,3}(-[A-Za-z0-9]{2,8})*')
LETTER = r'[^\W\d_]'
WORD = re.compile(LETTER + r'{2}|(?![\x00-\u024f])' + LETTER)  # a lone Latin letter is a name in a drawing or a formula

# JSON fields whose text a reader sees; every other field (ids, code, expressions, links) stays as it is
TEXT = set('''text simple detailed eli5 problem answer why q model hint note summary caption title label check front back
    intro subtitle glance items head rows options wrong points goals keyPoints say unit subject audience disclaimer
    glanceExtra unitName unitPlural instructions alt xLabel yLabel short presetLabel codeTitle traceTitle traceHead
    keyLabel placeholder tex svg'''.split())
# inside the props of an interactive these are values it computes with
PROPS_ONLY_VALUES = {'options', 'values', 'answer', 'items'}


def read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def read_json(p):
    try:
        return json.loads(read(p))
    except json.JSONDecodeError as e:
        sys.exit(f'{p} is not valid JSON: {e}')


def is_text(s):
    """Something to translate: a word outside formulas, code and links that show the title of their topic."""
    words = re.sub(r'```[\s\S]*?```', '', s.replace('\\$', ''))
    words = re.sub(r'\$\$[\s\S]+?\$\$|\$[^$\n]+?\$', lambda m: ' '.join(tex_words(m[0])), words)
    words = re.sub(r'`[^`\n]+`|\[\[[^\]|]+\]\]|\[\^[^\]]+\]|https?://\S+', '', words)
    return bool(WORD.search(words))


def tex_words(tex):
    return [m for m in re.findall(r'\\(?:text|textbf|textit|textrm|mbox)\s*\{([^{}]*)\}', tex) if WORD.search(m)]


def mapped(node, f, key='', props=False):
    """A copy of a content object with f() applied to every text a reader sees."""
    if isinstance(node, str):
        if key == 'svg':
            safe = lambda s: f(s).replace('<', '&lt;').replace('"', '&quot;') if WORD.search(s) else s
            node = re.sub(r'(?<=>)([^<>]+)(?=</?(?:text|tspan|title|desc)\b)', lambda m: safe(m[1]), node)
            return re.sub(r'(aria-label=")([^"]*)"', lambda m: m[1] + safe(m[2]) + '"', node)
        if key == 'tex':
            return f(node) if tex_words(node) else node
        return f(node) if key and is_text(node) else node
    if isinstance(node, list):
        return [mapped(x, f, key, props) for x in node]
    if isinstance(node, dict):
        out = {}
        for k, v in node.items():
            inside = props or k == 'props'
            shown = k in TEXT and not (inside and k in PROPS_ONLY_VALUES)
            if k == 'values' or (k == 'sources' and not inside):
                out[k] = [{**s, 'note': f(s['note'])} if is_text(s.get('note') or '') else s for s in v] if k == 'sources' else v
            elif k == 'sections' and isinstance(v, list):  # test.sections: the only "name" on screen
                out[k] = [{**s, 'name': f(s['name'])} if s.get('name') else s for s in v]
            else:
                out[k] = mapped(v, f, k if shown else '', inside)
        return out
    return node


def texts(node):
    """Every text of a content object, once, in order."""
    seen = {}
    mapped(node, lambda s: seen.setdefault(s, s))
    return list(seen)


def js_string(s):
    return re.sub(r"\\u([0-9a-fA-F]{4})|\\(.)", lambda m: chr(int(m[1], 16)) if m[1] else {'n': '\n', 't': '\t'}.get(m[2], m[2]), s)


def calls(code, name):
    """The first argument of every name('...') call."""
    return [js_string(m[1] or m[2] or '') for m in re.finditer(name + r'''\(\s*(?:'((?:[^'\\\n]|\\.)*)'|"((?:[^"\\\n]|\\.)*)")''', code)]


def ui_texts():
    """The engine's own texts, taken from its source: T('...'), N('...') and the two tables that read formulas aloud."""
    code = ''.join(read(os.path.join(HERE, f)) for f in ('template.html', 'modes.js'))
    out = calls(code, r'(?<![\w.$])[TN]')
    for table in ('CMDW', 'CHW'):
        out += re.findall(r"""['\w]:'([^']*)'""", re.search(r'const ' + table + r' = \{(.*?)\};', code)[1])
    return [s for s in dict.fromkeys(out) if re.search(LETTER, re.sub(r'\{\d\}', '', s))]


def widget_texts(widgets):
    ui = set(ui_texts())  # a widget may use the engine's texts, such as 'Answer:'
    return [s for s in dict.fromkeys(s for _, code in widgets for s in calls(code, r'(?:StudyBook|\bapi)\.t')) if s not in ui]


def is_english(lang):
    return lang.split('-')[0] == 'en'


def ui_pack(lang):
    """The engine's texts in this language, or {}: pt-BR falls back to pt."""
    for name in (lang, lang.split('-')[0]):
        p = os.path.join(HERE, 'lang', name + '.json')
        if os.path.exists(p):
            return read_json(p)
    return {}


def path(book_dir, lang):
    return os.path.join(book_dir, 'lang', lang + '.json')


def load(book_dir):
    """{language: {text: translation}} from BOOK_DIR/lang/."""
    d = os.path.join(book_dir, 'lang')
    return {f[:-5]: read_json(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith('.json')} if os.path.isdir(d) else {}


def base_language(book):
    return str((book.get('meta') or {}).get('language') or 'en')


def needed(book, widgets, lang):
    """{part: [texts]} that lang/LANG.json has to translate."""
    parts = {}
    if not is_english(lang):
        pack = ui_pack(lang)
        parts['ui'] = [s for s in ui_texts() if s not in pack]
    if lang != base_language(book):
        parts['widgets'] = widget_texts(widgets)
        parts['book'] = texts({k: v for k, v in book.items() if k != 'topics'})
        for t in book.get('topics') or []:
            parts[str(t.get('id'))] = texts(t)
    return parts


def missing(book, widgets, lang, own):
    out, seen = {}, set()
    for part, ss in needed(book, widgets, lang).items():
        new = [s for s in ss if not own.get(s) and s not in seen]
        seen.update(new)
        if new:
            out[part] = new
    return out


def data(book, widgets, langs):
    """What the page needs per language, the book's own first: {lang: {"t": texts of engine and widgets, "book": translated book}}."""
    base, ui, out = base_language(book), set(ui_texts()), {}
    for lang in [base] + [x for x in langs if x != base]:
        own = langs.get(lang) or {}
        t = {} if is_english(lang) else {s: x for s, x in {**own, **ui_pack(lang)}.items() if s in ui}
        out[lang] = {'t': t}
        if lang != base:
            t.update({s: own[s] for s in widget_texts(widgets) if s in own})
            out[lang]['book'] = mapped(book, lambda s: own.get(s) or s)
    return out


def marks(s):
    """What a translation has to keep: links, citations, formulas, code, placeholders and tags."""
    raw = re.sub(r'\\\$', '', s)
    fences = re.findall(r'```[\s\S]*?```', raw)
    raw = re.sub(r'```[\s\S]*?```', '', raw)
    code = fences + re.findall(r'`([^`\n]+)`', raw)
    math = re.findall(r'\$\$[\s\S]+?\$\$|\$[^$\n]+?\$', re.sub(r'`[^`\n]+`', '', raw)) or [raw] * bool(tex_words(raw))
    # only the words inside \text{} change; 0{,}5 is how TeX writes a decimal comma
    math = sorted(re.sub(r'(\\(?:text\w*|mbox)\s*)\{[^{}]*\}', r'\1', m).replace('{,}', '.') for m in math)
    return {'links to topics': sorted(re.findall(r'\[\[([^\]|]+)', raw)), 'citations': sorted(re.findall(r'\[\^([^\]:]+)', raw)), 'formulas': math,
            '`code`': sorted(code), 'web links': sorted(re.findall(r'\]\((https?://[^)\s]+)', raw)), 'placeholders': sorted(set(re.findall(r'\{\d\}', raw))),
            'number of **bold** marks': raw.count('**')}


def problems(src, out, ui=False):
    """Why a translation cannot be used, or []."""
    if not isinstance(out, str) or not out.strip():
        return ['is empty']
    a, b = marks(src), marks(out)
    skip = {'placeholders'} if ui else set()  # a language may not need the word for "chapter" in a label
    bad = [f'{k} differ: {a[k]} became {b[k]}' for k in a if k not in skip and a[k] != b[k]]
    if ui and set(b['placeholders']) - set(a['placeholders']):
        bad.append('has a placeholder that the text does not have')
    if ui and (re.search(r'["\\]', out) or sorted(re.findall(r'<[^>]*>', src)) != sorted(re.findall(r'<[^>]*>', out))):
        bad.append('must have the same HTML tags and no straight double quotes or backslashes')
    if out.count('{') != out.count('}') and src.count('{') == src.count('}'):
        bad.append('has unbalanced braces')
    return bad


def todo(book, widgets, book_dir, lang):
    d = path(book_dir, lang)[:-5] + '.todo'
    parts = missing(book, widgets, lang, load(book_dir).get(lang) or {})
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        if f.endswith('.json') and not f.endswith('.out.json'):
            os.remove(os.path.join(d, f))
    for part, ss in parts.items():
        with open(os.path.join(d, part + '.json'), 'w', encoding='utf-8') as f:
            json.dump({str(i + 1): s for i, s in enumerate(ss)}, f, ensure_ascii=False, indent=1)
        print(f'{len(ss):5} texts, {sum(map(len, ss)):7} characters  {os.path.join(d, part + ".json")}')
    if not parts:
        os.path.isdir(d) and not os.listdir(d) and os.rmdir(d)
        print(f'Nothing to translate: {lang} is complete.')
    else:
        print('For each file write NAME.out.json next to it: {"1": "translation", ...}. Then run: translate.py add')


def add(book_dir, lang):
    p = path(book_dir, lang)
    d = p[:-5] + '.todo'
    done = load(book_dir).get(lang) or {}
    bad, n, ui = 0, 0, set(ui_texts())
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not f.endswith('.out.json'):
            continue
        src_file = os.path.join(d, f.replace('.out.json', '.json'))
        if not os.path.exists(src_file):
            print(f'{f}: there is no list {os.path.basename(src_file)} for it; run todo again'); bad += 1
            continue
        src, out = read_json(src_file), read_json(os.path.join(d, f))
        left = {}
        for k, s in src.items():
            why = problems(s, out.get(k), s in ui and f == 'ui.out.json')
            if why:
                left[k] = s; bad += 1
                print(f'{f} "{k}": {"; ".join(why)}\n    {s[:110]!r}')
            else:
                done[s] = out[k]; n += 1
        if not left:
            os.remove(src_file); os.remove(os.path.join(d, f))
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(done, f, ensure_ascii=False, indent=1)
    if os.path.isdir(d) and not os.listdir(d):
        os.rmdir(d)
    print(f'{n} translations are in {p}.' + (f' {bad} problem(s): fix them in the .out.json files and run add again.' if bad else ''))
    return bad


def pseudo(s):
    """The text with accents on its vowels; formulas, code, links, tags and placeholders stay as they are."""
    if '$' not in s and tex_words(s):
        s = re.sub(r'(\\(?:text\w*|mbox)\s*\{)([^{}]*)', lambda m: m[1] + '\0' + m[2] + '\0', s)
        return ''.join(p.translate(ACCENTS) if i % 2 else p for i, p in enumerate(s.split('\0')))
    keep = re.compile(r'(```[\s\S]*?```|\\\$|`[^`\n]+`|\$\$[\s\S]+?\$\$|\$[^$\n]+?\$|\[\[[^\]|]+(?:\||\]\])|\[\^[^\]]+\]|\]\([^)]*\)|<[^>]*>|&\w+;|\{\d\})')
    return ''.join(p if i % 2 else p.translate(ACCENTS) for i, p in enumerate(keep.split(s)))


ACCENTS = str.maketrans('aeiouyAEIOUY', 'àéîõûýÀÉÎÕÛÝ')


def recover(html, book_dir):
    part = lambda i: re.search(r'<script id="' + i + r'" type="application/json">(.*?)</script>', html, re.S)
    if not part('lang-data'):
        return print('This book was built before books had languages: there is nothing to recover.')
    book, langs = json.loads(part('book-data')[1]), json.loads(part('lang-data')[1])
    os.makedirs(os.path.join(book_dir, 'lang'), exist_ok=True)
    for lang, x in langs.items():
        a, b = [], []
        if x.get('book'):
            mapped(book, lambda s: a.append(s) or s); mapped(x['book'], lambda s: b.append(s) or s)
            if len(a) != len(b):
                print(f'{lang}: a few texts could not be matched'); a = b = []
        own = {**dict(zip(a, b)), **{s: v for s, v in x['t'].items() if ui_pack(lang).get(s) != v}}
        if own:
            with open(path(book_dir, lang), 'w', encoding='utf-8') as f:
                json.dump(own, f, ensure_ascii=False, indent=1)
            print(f'{len(own)} translations: {path(book_dir, lang)}')


def main():
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == 'pseudo':
        import build
        os.makedirs(os.path.join(a[1], 'lang'), exist_ok=True)
        with open(path(a[1], 'qps'), 'w', encoding='utf-8') as f:
            json.dump({s: pseudo(s) for ss in needed(*build.load(a[1]), 'qps').values() for s in ss}, f, ensure_ascii=False, indent=1)
        return print(f'Wrote {path(a[1], "qps")}. Build, run check_book.py, then delete the file.')
    if len(a) != 3 or a[0] not in ('todo', 'add', 'recover'):
        sys.exit(__doc__)
    if a[0] == 'recover':
        return recover(read(a[1]), a[2])
    if not TAG.fullmatch(a[2]):
        sys.exit(f'"{a[2]}" is not a language tag; use one like de, fr, ar or pt-BR')
    if a[0] == 'add':
        sys.exit(1 if add(a[1], a[2]) else 0)
    import build
    todo(*build.load(a[1]), a[1], a[2])


if __name__ == '__main__':
    main()
