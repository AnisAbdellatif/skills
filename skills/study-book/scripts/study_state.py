#!/usr/bin/env python3
"""Study-book state: init | status | coverage | due | grade. Stdlib only.

  study_state.py init BOOK_DIR
  study_state.py status BOOK_DIR
  study_state.py coverage BOOK_DIR            exit 1 if a source section is unmapped or a topic file is missing
  study_state.py due BOOK_DIR [--max 3]       cards due today (capped warm-up)
  study_state.py grade BOOK_DIR CARD_ID right|wrong
"""
import argparse, datetime as dt, json, sys
from pathlib import Path

BOXES = [1, 2, 4, 8, 16]  # days until next review per Leitner box
FILES = {'coverage.json': {'sections': {}, 'topics': []}, 'progress.json': {'topics': {}, 'last': ''}, 'cards.json': {}}


def sdir(book):
    return Path(book) / '.study'


def load(book, name):
    """Parse a state file; a file that exists but does not parse is blocked, never overwritten."""
    p = sdir(book) / name
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except FileNotFoundError:
        sys.exit(f'missing {p}: run init')
    except json.JSONDecodeError as e:
        sys.exit(f'BLOCKED: {p} is not valid JSON ({e}). Ask the user to restore it; do not recreate it.')


def save(book, name, data):
    p = sdir(book) / name
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    tmp.replace(p)


def init(book):
    sdir(book).mkdir(parents=True, exist_ok=True)
    for name, empty in FILES.items():
        if not (sdir(book) / name).exists():
            save(book, name, empty)
    (sdir(book) / 'unknowns.md').touch()
    print(f'initialised {sdir(book)}')


def coverage(book):
    c = load(book, 'coverage.json')
    bad = []
    if not c['sections']:
        bad.append('coverage.json has no sections')
    for sec, tgt in c['sections'].items():
        if tgt.startswith('skipped:'):
            if not tgt[8:].strip():
                bad.append(f'section "{sec}": skipped without a reason')
        elif tgt not in c['topics']:
            bad.append(f'section "{sec}": maps to unknown topic "{tgt}"')
    for t in c['topics']:
        if not list((Path(book) / 'topics').glob(f'{t}*.json')):
            bad.append(f'topic "{t}": no topics/{t}*.json file')
    for b in bad:
        print('FAIL', b)
    print('coverage ok' if not bad else f'{len(bad)} problem(s)')
    return 1 if bad else 0


def status(book):
    p, c = load(book, 'progress.json'), load(book, 'cards.json')
    today = dt.date.today().isoformat()
    for t, s in p['topics'].items():
        print(f"{t}: {s['status']} (independent {s['independent']}, transfer {s['transfer']}, delayed {s['delayed']})")
    print(f"cards: {len(c)}, due: {sum(1 for x in c.values() if x['due'] <= today)}")


def due(book, n):
    today = dt.date.today().isoformat()
    ids = sorted((k for k, v in load(book, 'cards.json').items() if v['due'] <= today), key=lambda k: load(book, 'cards.json')[k]['due'])
    print('\n'.join(ids[:n]))


def grade(book, card, result):
    c = load(book, 'cards.json')
    x = c.setdefault(card, {'box': 1, 'due': '', 'reps': 0, 'lapses': 0})
    x['reps'] += 1
    if result == 'right':
        x['box'] = min(x['box'] + 1, len(BOXES))
    else:
        x['box'], x['lapses'] = 1, x['lapses'] + 1
    x['due'] = (dt.date.today() + dt.timedelta(days=BOXES[x['box'] - 1])).isoformat()
    save(book, 'cards.json', c)
    print(f"{card}: box {x['box']}, due {x['due']}")


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['init', 'status', 'coverage', 'due', 'grade'])
    ap.add_argument('book')
    ap.add_argument('card', nargs='?')
    ap.add_argument('result', nargs='?', choices=['right', 'wrong'])
    ap.add_argument('--max', type=int, default=3)
    a = ap.parse_args()
    if a.cmd == 'grade' and not (a.card and a.result):
        ap.error('grade needs CARD_ID and right|wrong')
    sys.exit({'init': lambda: init(a.book), 'status': lambda: status(a.book), 'coverage': lambda: coverage(a.book),
              'due': lambda: due(a.book, a.max), 'grade': lambda: grade(a.book, a.card, a.result)}[a.cmd]() or 0)
