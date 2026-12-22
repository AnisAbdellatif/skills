"""The validator must reject broken books, and typed numbers must be read the way people write them (needs node)."""
import copy, json, re, shutil, subprocess, sys, types, unittest, zlib
from pathlib import Path

import build

HERE = Path(__file__).parent


def errors(change):
    """Errors for the example book after change(book)."""
    book, widgets = build.load(HERE / 'example-book')
    book = copy.deepcopy(book)
    change(book)
    build.errors.clear(); build.warnings.clear()
    build.validate(book, widgets, False)
    return '\n'.join(build.errors)



class PdfPages(unittest.TestCase):
    def ends(self, *blocks):
        """Reports for blocks given as (kind, page, first line, last line), in px, on pages of 996 px."""
        sys.modules.setdefault('playwright.sync_api', types.SimpleNamespace(sync_playwright=None))  # only the browser part needs it
        sys.modules.setdefault('playwright', types.ModuleType('playwright'))
        from check_book import page_ends
        pdf = b'1 0 obj\n<</Length 9>>\nstream\n' + zlib.compress(b'.24 0 0 -.24 0 842.88 cm\nq\n3.125 0 0 3.125 165.6 187.5 cm\n') + b'\nendstream\n'
        for n in (2, 3):
            pdf += b'%d 0 obj\n<</Type /Page\n/MediaBox [0 0 595.92 842.88]\n/Contents 1 0 R>>\nendobj\n' % n
        out = []
        for i, (kind, page, a, b) in enumerate(blocks):
            for k, y in (('a', a), ('b', b)):
                p, y = (page + 1, y - 996) if y > 996 else (page, y)
                pdf += b'/zz-%s%d [%d 0 R /XYZ 0 %.2f 0]\n' % (k.encode(), i, p + 2, 842.88 - y * .75)
            out.append({'text': kind, 'lh': 24, 'h': 0, 'title': kind == 'title', 'box': False, 'leadin': kind == 'leadin', 'section': page if kind == 'chapter' else 0})
        return page_ends(out, b'\n' + pdf)

    def test_page_ends(self):
        for name, blocks, want in [
            ('title last', [('text', 0, 0, 900), ('title', 0, 950, 950), ('text', 1, 0, 80)], 'a title:'),
            ('announcing line last', [('leadin', 0, 950, 950), ('text', 1, 0, 80)], 'announces'),
            ('one line of a longer text', [('text', 0, 965, 1040), ('text', 1, 90, 90)], 'one line'),
            ('title and one line', [('title', 0, 900, 900), ('text', 0, 940, 940), ('text', 1, 0, 80)], 'scrap'),
            ('title and four lines', [('title', 0, 800, 800), ('text', 0, 840, 912), ('text', 1, 0, 80)], ''),
            ('title at the top of the next page', [('text', 0, 0, 900), ('title', 0, 993, 993), ('text', 1, 40, 80)], ''),
            ('end of a chapter', [('text', 0, 0, 40), ('title', 0, 60, 60), ('chapter', 1, 0, 80)], ''),
        ]:
            with self.subTest(name):
                got = self.ends(*blocks)
                self.assertTrue(want in got[0] if want and got else not (want or got), got)


class Validator(unittest.TestCase):
    def test_example_book_is_valid(self):
        self.assertEqual(errors(lambda b: None), '')

    def test_broken_books(self):
        mcq = lambda b: next(q for t in b['topics'] for q in t['quiz'] if q.get('options') and isinstance(q['answer'], int))
        block = lambda text: lambda b: b['topics'][0]['blocks'].append({'type': 'text', 'text': text})
        for name, change, want in [
            ('no id', lambda b: b['meta'].pop('id'), '"id" must be'),
            ('id with capitals', lambda b: b['meta'].update(id='My Book'), '"id" must be'),
            ('answer out of range', lambda b: mcq(b).update(answer=99), 'answer'),
            ('link to nowhere', block('See [[no-such-topic]].'), 'no-such-topic'),
            ('unknown source', block('A fact.[^nobody:p. 1]'), 'nobody'),
            ('unclosed math', block('Cost is $n^2 here.'), 'odd number of $'),
        ]:
            with self.subTest(name):
                self.assertIn(want, errors(change))

    def test_rebuild_protects_progress(self):
        built = lambda b: '<script id="book-data" type="application/json">' + json.dumps(b) + '</script>'
        old, _ = build.load(HERE / 'example-book')
        t = lambda b: b['topics'][0]
        for name, change, want in [
            ('same', lambda b: None, ''),
            ('added at the end', lambda b: (t(b)['flashcards'].append({'front': 'n'}), t(b)['quiz'].append({'q': 'n'})), ''),
            ('text corrected', lambda b: t(b)['flashcards'][0].update(front='better words'), ''),
            ('last one removed', lambda b: t(b)['flashcards'].pop(), ''),
            ('card inserted', lambda b: t(b)['flashcards'].insert(0, {'front': 'n'}), 'flashcards[0] moved'),
            ('question removed', lambda b: t(b)['quiz'].pop(0), 'quiz[1] moved'),
            ('topic renamed', lambda b: t(b).update(id='other'), 'gone or renamed'),
            ('book renamed', lambda b: b['meta'].update(id='other'), 'all progress'),
        ]:
            with self.subTest(name):
                new = copy.deepcopy(old)
                change(new)
                build.errors.clear()
                build.check_rebuild(new, built(old), False)
                self.assertEqual(len(build.errors), bool(want), build.errors)
                self.assertIn(want, ''.join(build.errors))
        build.errors.clear()
        build.check_rebuild(old, built(old) + 'const WEBFONTS = false;', False)
        self.assertIn('--offline', build.errors[0])

    def test_slug(self):
        self.assertEqual([build.slug(m) for m in ({'id': 'a-b', 'title': 'T'}, {'title': 'Big  Idea!'}, {})], ['a-b', 'big-idea-', 'book'])


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class Numbers(unittest.TestCase):
    def test_read_num(self):
        fn = re.search(r'(?ms)^function readNum.*?^}', (HERE / 'template.html').read_text(encoding='utf-8'))[0]
        cases = [(['3.5'], [3.5]), (['3,5'], [3.5]), (['−2'], [-2]), (['1,234.5'], [1234.5]), (['1.234,5'], [1234.5]), (['1 200'], [1200]),
                 (['1,234'], [1234, 1.234]), (['2×10^3'], [2000]), (['2e-3'], [0.002]), (['5 ms', 'ms'], [5]), (['40%'], [40]), (['.5'], [0.5]),
                 (['1/2'], []), (['abc'], []), (['1,2,3'], []), (['0x10'], []), (['5 kg', 'ms'], []), (['-'], [])]
        out = subprocess.run(['node', '-e', fn + ';console.log(JSON.stringify(' + json.dumps([a for a, _ in cases]) + '.map(a => readNum(...a))))'], capture_output=True, text=True, check=True).stdout
        for (a, want), got in zip(cases, json.loads(out)):
            self.assertEqual(got, want, a)


if __name__ == '__main__':
    unittest.main()
