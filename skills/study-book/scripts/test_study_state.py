import datetime as dt, json, subprocess, sys, tempfile, unittest
from pathlib import Path

S = str(Path(__file__).with_name('study_state.py'))
TODAY = dt.date.today()


def run(*a):
    r = subprocess.run([sys.executable, S, *a], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


class StudyState(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.book({'meta': {'id': 'my-book'}, 'order': ['growth']})
        self.topic({})
        run('init', self.d)

    def book(self, b):
        (Path(self.d) / 'book.json').write_text(json.dumps(b))

    def topic(self, change):
        """File name and id differ on purpose: ids come from the JSON, as in the engine."""
        t = {'id': 'growth', 'goals': ['g'], 'examples': [{}, {}, {}], 'quiz': [{}], 'flashcards': [{'front': 'F0', 'back': 'B0'}, {'front': 'F1', 'back': 'B1'}], **change}
        (Path(self.d) / 'topics').mkdir(exist_ok=True)
        (Path(self.d) / 'topics' / '01-growth-rates.json').write_text(json.dumps(t))

    def state(self, name, data=None):
        p = Path(self.d) / '.study' / name
        if data is not None:
            p.write_text(json.dumps(data))
        return json.loads(p.read_text())

    def cov(self, sections):
        self.state('coverage.json', {'sections': sections})
        return run('coverage', self.d)

    def test_coverage_passes(self):
        self.assertEqual(self.cov({'ch1': 'growth', 'ch2': 'skipped: out of scope'}), (0, 'coverage ok\n'))

    def test_coverage_mapping_problems(self):
        code, out = self.cov({'ch1': 'zzz', 'ch2': 'skipped: '})
        self.assertEqual(code, 1)
        for x in ('unknown topic "zzz"', 'without a reason', 'no source section maps'):
            self.assertIn(x, out)
        self.assertEqual(self.cov({})[0], 1)

    def test_coverage_incomplete_topic(self):
        self.topic({'goals': [], 'examples': [{}], 'quiz': []})
        out = self.cov({'ch1': 'growth'})[1]
        for x in ('no goals', 'fewer than 3', 'no quiz'):
            self.assertIn(x, out)
        self.book({'order': ['growth'], 'features': {'examples': False, 'quizzes': False}})
        self.assertIn('1 problem', self.cov({'ch1': 'growth'})[1])

    def test_coverage_names_sources_without_notes(self):
        self.book({'order': ['growth'], 'sources': [{'id': 'a', 'title': 'A'}, {'id': 'b', 'title': 'B'}]})
        notes = Path(self.d) / '.study' / 'notes'
        notes.mkdir()
        (notes / 'a.md').write_text('A')
        code, out = self.cov({'ch1': 'growth'})
        self.assertEqual(code, 0)  # a book made before notes existed still passes
        self.assertIn('NOTE source "b"', out)
        self.assertNotIn('source "a"', out)

    def test_blocked_state_is_not_overwritten(self):
        p = Path(self.d) / '.study' / 'cards.json'
        p.write_text('{oops')
        code, out = run('status', self.d)
        self.assertNotEqual(code, 0)
        self.assertIn('BLOCKED', out)
        run('init', self.d)
        self.assertEqual(p.read_text(), '{oops')

    def test_cards_come_from_the_book(self):
        out = run('due', self.d)[1]
        self.assertIn('growth:0\n  front: F0\n  back: B0', out)
        self.assertIn('2 due', out)
        self.assertIn('box 1', run('grade', self.d, 'growth:0', 'right')[1])
        self.assertIn('1 due', run('due', self.d)[1])
        self.assertIn('box 2', run('grade', self.d, 'growth:0', 'right')[1])
        self.assertIn('box 1', run('grade', self.d, 'growth:0', 'wrong')[1])
        self.assertNotEqual(run('grade', self.d, 'growth:9', 'right')[0], 0)
        self.assertNotIn('growth:9', self.state('cards.json'))

    def test_log_tiers(self):
        log = lambda *a: run('log', self.d, 'growth', *a)
        self.assertIn('taught', log('taught')[1])
        self.assertIn('practiced', log('assisted', '--hints', '2')[1])
        self.assertNotEqual(log('delayed')[0], 0)
        self.assertIn('practiced', log('independent')[1])
        self.assertNotEqual(log('delayed')[0], 0, 'same day is not delayed')
        p = self.state('progress.json')
        p['topics']['growth']['independentOn'] = (TODAY - dt.timedelta(days=1)).isoformat()
        self.state('progress.json', p)
        self.assertIn('mastered', log('delayed')[1])
        self.assertIn('hints 2', run('status', self.d)[1])
        self.assertNotEqual(run('log', self.d, 'nope', 'taught')[0], 0)

    def test_import(self):
        ms = lambda days: (dt.datetime.now() + dt.timedelta(days=days)).timestamp() * 1000
        f = Path(self.d) / 'p.json'
        run('grade', self.d, 'growth:0', 'right')
        self.state('cards.json', {**self.state('cards.json'), 'growth:1': {'box': 1, 'due': (TODAY - dt.timedelta(days=9)).isoformat(), 'reps': 4, 'lapses': 1}})
        f.write_text(json.dumps({'format': 'study-book-progress', 'book': 'my-book', 'done': ['growth', 'gone'], 'qstats': {'growth:0': {'ok': True}},
                                 'cards': {'growth:0': {'box': 1, 'due': ms(-5)}, 'growth:1': {'box': 3, 'due': ms(4)}, 'gone:0': {'box': 1, 'due': ms(1)}}}))
        self.assertIn('1 newer card', run('import', self.d, str(f))[1])
        c = self.state('cards.json')
        self.assertEqual(c['growth:0']['due'], (TODAY + dt.timedelta(days=1)).isoformat(), 'the older browser review must not win')
        self.assertEqual((c['growth:1']['box'], c['growth:1']['reps']), (3, 4))
        self.assertNotIn('gone:0', c)
        self.assertIn('growth: taught (quiz 1/1)', run('status', self.d)[1])
        before = (Path(self.d) / '.study' / 'cards.json').read_text()
        for bad in ('{}', '[]', 'x', '{"format": "study-book-progress", "book": "my-book", "cards": {"growth:0": {"box": 99, "due": 1}}}',
                    '{"format": "study-book-progress", "book": "other", "done": ["growth"]}', '{"format": "study-book-progress", "done": ["growth"]}'):
            f.write_text(bad)
            self.assertNotEqual(run('import', self.d, str(f))[0], 0, bad)
        self.assertEqual((Path(self.d) / '.study' / 'cards.json').read_text(), before)


if __name__ == '__main__':
    unittest.main()
