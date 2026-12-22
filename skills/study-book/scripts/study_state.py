#!/usr/bin/env python3
"""Study-book state in BOOK_DIR/.study. Stdlib only. This script is the only writer of the JSON files.

  study_state.py init BOOK_DIR
  study_state.py coverage BOOK_DIR            exit 1 if a source section is unmapped or a topic is incomplete
  study_state.py status BOOK_DIR
  study_state.py due BOOK_DIR [--max 3]       cards due today, with both sides (new cards count as due)
  study_state.py grade BOOK_DIR CARD_ID right|wrong
  study_state.py log BOOK_DIR TOPIC_ID taught|assisted|independent|transfer|delayed [--hints N] [--rounds N]
  study_state.py import BOOK_DIR FILE.json    merge the progress file saved from the book (Settings > Save to a file)
"""
import argparse, datetime as dt, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'engine'))
import build

BOXES = [0, 1, 2, 4, 8, 16, 32]  # days until the next review per Leitner box; same scale as BOXDAYS in the engine
FILES = {'coverage.json': {'sections': {}}, 'progress.json': {'topics': {}, 'last': ''}, 'cards.json': {}}
TODAY = dt.date.today()


def load(book, name):
    """Parse a state file; a file that exists but does not parse is blocked, never overwritten."""
    p = Path(book) / '.study' / name
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except FileNotFoundError:
        sys.exit(f'missing {p}: run init')
    except json.JSONDecodeError as e:
        sys.exit(f'BLOCKED: {p} is not valid JSON ({e}). Ask the user to restore it; do not recreate it.')


def save(book, name, data):
    p = Path(book) / '.study' / name
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    tmp.replace(p)


def content(book):
    """The book as the engine sees it, and its topics by id."""
    try:
        b, _ = build.load(book)
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f'cannot read the book in {book}: {e}')
    if build.errors:
        sys.exit('\n'.join(build.errors))
    return b, {t.get('id'): t for t in b.get('topics') or []}


def cards(topics):
    """Card ids are topicId:index, as in the browser."""
    return {f'{t}:{i}': c for t, x in topics.items() for i, c in enumerate(x.get('flashcards') or [])}


def init(a):
    (Path(a.book) / '.study').mkdir(parents=True, exist_ok=True)
    for name, empty in FILES.items():
        if not (Path(a.book) / '.study' / name).exists():
            save(a.book, name, empty)
    (Path(a.book) / '.study' / 'unknowns.md').touch()
    print(f'initialised {Path(a.book) / ".study"}')


def coverage(a):
    sections = load(a.book, 'coverage.json')['sections']
    b, topics = content(a.book)
    feats, min_ex = b.get('features') or {}, (b.get('settings') or {}).get('minExamples', 3)
    bad = [] if sections else ['coverage.json has no sections']
    for sec, tgt in sections.items():
        if tgt.startswith('skipped:'):
            if not tgt[8:].strip():
                bad.append(f'section "{sec}": skipped without a reason')
        elif tgt not in topics:
            bad.append(f'section "{sec}": maps to unknown topic "{tgt}"')
    for t, x in topics.items():
        if t not in sections.values():
            bad.append(f'topic "{t}": no source section maps to it')
        if not x.get('goals'):
            bad.append(f'topic "{t}": no goals')
        if feats.get('examples', True) and not x.get('examplesOptional') and len(x.get('examples') or []) < min_ex:
            bad.append(f'topic "{t}": fewer than {min_ex} worked examples')
        if feats.get('quizzes', True) and not x.get('quiz'):
            bad.append(f'topic "{t}": no quiz questions')
    for s in b.get('sources') or []:
        if not (Path(a.book) / '.study' / 'notes' / f'{s.get("id")}.md').exists():
            print(f'NOTE source "{s.get("id")}": no .study/notes/{s.get("id")}.md, so a later change may need the source again')
    for x in bad:
        print('FAIL', x)
    print(f'{len(bad)} problem(s)' if bad else 'coverage ok')
    return 1 if bad else 0


def is_due(state, card):
    return card not in state or state[card]['due'] <= TODAY.isoformat()


def tier(s):
    if s.get('independent') and s.get('delayed'):
        return 'mastered'
    return 'practiced' if s.get('assisted') or s.get('independent') else 'taught' if s.get('taught') else 'todo'


def status(a):
    p, c = load(a.book, 'progress.json'), load(a.book, 'cards.json')
    _, topics = content(a.book)
    for t in topics:
        s = p['topics'].get(t, {})
        extra = [f'{k} {s[k]}' for k in ('assisted', 'independent', 'hints', 'rounds', 'quiz') if s.get(k)] + [k for k in ('transfer', 'delayed') if s.get(k)]
        print(f'{t}: {tier(s)}' + (f' ({", ".join(extra)})' if extra else ''))
    ids = cards(topics)
    print(f'cards: {len(ids)}, due: {sum(is_due(c, i) for i in ids)}; last session: {p["last"] or "none"}')


def due(a):
    state, ids = load(a.book, 'cards.json'), cards(content(a.book)[1])
    # reviews before new cards, oldest first
    todo = sorted((i for i in ids if is_due(state, i)), key=lambda i: (i not in state, state.get(i, {}).get('due', '')))
    for i in todo[:a.max]:
        print(f'{i}\n  front: {ids[i]["front"]}\n  back: {ids[i]["back"]}')
    print(f'{len(todo)} due')


def grade(a):
    if a.card not in cards(content(a.book)[1]):
        sys.exit(f'no card "{a.card}" in this book; `due` lists the ids')
    c = load(a.book, 'cards.json')
    x = c.setdefault(a.card, {'box': 0, 'due': '', 'reps': 0, 'lapses': 0})
    x['reps'] += 1
    if a.result == 'right':
        x['box'] = min(x['box'] + 1, len(BOXES) - 1)
    else:
        x['box'], x['lapses'] = 1, x['lapses'] + 1
    x['due'] = (TODAY + dt.timedelta(days=BOXES[x['box']])).isoformat()
    save(a.book, 'cards.json', c)
    print(f"{a.card}: box {x['box']}, due {x['due']}")


def log(a):
    if a.topic not in content(a.book)[1]:
        sys.exit(f'no topic "{a.topic}" in this book')
    p = load(a.book, 'progress.json')
    s = p['topics'].setdefault(a.topic, {})
    if a.event == 'delayed' and not s.get('independentOn', '9') < TODAY.isoformat():
        sys.exit('delayed needs an independent success on an earlier day; nothing was logged')
    if a.event in ('assisted', 'independent'):
        s[a.event] = s.get(a.event, 0) + 1
    else:
        s[a.event] = True
    if a.event == 'independent':
        s.setdefault('independentOn', TODAY.isoformat())
    for k in ('hints', 'rounds'):
        if getattr(a, k):
            s[k] = s.get(k, 0) + getattr(a, k)
    p['last'] = TODAY.isoformat()
    save(a.book, 'progress.json', p)
    print(f'{a.topic}: {tier(s)}')


def import_(a):
    """The browser knows what was read, clicked and flipped, not what was understood: it never raises a topic above taught."""
    try:
        d = json.loads(Path(a.file).read_text(encoding='utf-8'))
        assert d['format'] == 'study-book-progress'
        done = [str(t) for t in d.get('done') or []]
        quiz = {str(k): bool(v['ok']) for k, v in (d.get('qstats') or {}).items()}
        flips = {str(k): (int(v['box']), dt.date.fromtimestamp(v['due'] / 1000)) for k, v in (d.get('cards') or {}).items()}
        assert all(0 <= box < len(BOXES) for box, _ in flips.values())
    except (OSError, ValueError, KeyError, TypeError, AttributeError, AssertionError, OverflowError) as e:
        sys.exit(f'{a.file} is not a study-book progress file ({type(e).__name__}); nothing was changed')
    b, topics = content(a.book)
    if d.get('book') != build.slug(b.get('meta') or {}):
        sys.exit(f'{a.file} belongs to another book ({d.get("book")}); nothing was changed')
    p, c, ids, n = load(a.book, 'progress.json'), load(a.book, 'cards.json'), cards(topics), 0
    for t in topics:
        res = [ok for k, ok in quiz.items() if k.rpartition(':')[0] == t]
        if t in done or res:
            s = p['topics'].setdefault(t, {})
            if t in done:
                s['taught'] = True
            if res:
                s['quiz'] = f'{sum(res)}/{len(topics[t].get("quiz") or [])}'
    seen = lambda box, day: day - dt.timedelta(days=BOXES[box])  # when the card was last reviewed
    for i, (box, day) in flips.items():
        old = c.get(i)
        if i in ids and (not old or seen(box, day) > seen(old['box'], dt.date.fromisoformat(old['due']))):
            c[i] = {'reps': 0, 'lapses': 0, **(old or {}), 'box': box, 'due': day.isoformat()}
            n += 1
    save(a.book, 'progress.json', p)
    save(a.book, 'cards.json', c)
    print(f'imported {len([t for t in done if t in topics])} finished topic(s), {len(quiz)} answer(s), {n} newer card(s)')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    def cmd(name, fn, *args):
        s = sub.add_parser(name)
        s.set_defaults(fn=fn)
        s.add_argument('book')
        for names, kw in args:
            s.add_argument(names, **kw)
    cmd('init', init)
    cmd('coverage', coverage)
    cmd('status', status)
    cmd('due', due, ('--max', {'type': int, 'default': 3}))
    cmd('grade', grade, ('card', {}), ('result', {'choices': ['right', 'wrong']}))
    cmd('log', log, ('topic', {}), ('event', {'choices': ['taught', 'assisted', 'independent', 'transfer', 'delayed']}), ('--hints', {'type': int}), ('--rounds', {'type': int}))
    cmd('import', import_, ('file', {}))
    a = ap.parse_args()
    sys.exit(a.fn(a) or 0)
