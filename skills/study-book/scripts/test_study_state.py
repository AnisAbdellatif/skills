import json, subprocess, sys, tempfile, unittest
from pathlib import Path

S = str(Path(__file__).with_name('study_state.py'))


def run(*a):
    r = subprocess.run([sys.executable, S, *a], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


class StudyState(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        run('init', self.d)

    def cov(self, data):
        (Path(self.d) / '.study' / 'coverage.json').write_text(json.dumps(data))
        return run('coverage', self.d)

    def test_coverage_passes(self):
        (Path(self.d) / 'topics').mkdir()
        (Path(self.d) / 'topics' / '01-a.json').write_text('{}')
        self.assertEqual(self.cov({'sections': {'ch1': '01-a', 'ch2': 'skipped: out of scope'}, 'topics': ['01-a']})[0], 0)

    def test_coverage_fails_on_unknown_topic_and_missing_file(self):
        code, out = self.cov({'sections': {'ch1': 'zzz'}, 'topics': ['01-a']})
        self.assertEqual(code, 1)
        self.assertIn('unknown topic', out)
        self.assertIn('no topics/01-a', out)

    def test_blocked_state_is_not_overwritten(self):
        p = Path(self.d) / '.study' / 'cards.json'
        p.write_text('{oops')
        code, out = run('status', self.d)
        self.assertNotEqual(code, 0)
        self.assertIn('BLOCKED', out)
        run('init', self.d)
        self.assertEqual(p.read_text(), '{oops')

    def test_grade_moves_boxes(self):
        self.assertIn('box 2', run('grade', self.d, 'c1', 'right')[1])
        self.assertIn('box 1', run('grade', self.d, 'c1', 'wrong')[1])


if __name__ == '__main__':
    unittest.main()
