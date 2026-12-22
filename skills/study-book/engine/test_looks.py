"""Every look must be readable: text contrast of each token block in looks.css and template.html (WCAG AA, AAA for "contrast")."""
import re, unittest
from pathlib import Path

import build

HERE = Path(__file__).parent
CSS = (HERE / 'template.html').read_text(encoding='utf-8').split('/* ===== base')[0] + (HERE / 'looks.css').read_text(encoding='utf-8').split('/* ===== shared')[0]


def tokens(look, theme):
    """Apply the token blocks in cascade order: base, base dark, look, look dark."""
    out = {}
    for sel in (':root', ':root[data-theme=dark]', f':root[data-look={look}]', f':root[data-look={look}][data-theme=dark]'):
        if 'dark' in sel and theme != 'dark':
            continue
        for body in re.findall(r'(?m)^' + re.escape(sel) + r'\{([^}]*)\}', CSS):
            out.update(re.findall(r'--([\w-]+):(#[0-9a-f]{3,6})\b', body))
    return out


def lum(h):
    h = h[1:] if len(h) == 7 else ''.join(c * 2 for c in h[1:])
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def ratio(a, b):
    a, b = sorted((lum(a), lum(b)), reverse=True)
    return (a + .05) / (b + .05)


PAIRS = [(f, b) for f in ('ink', 'soft', 'faint') for b in ('page', 'card', 'bg', 'mist')] + \
        [(f, f + '-bg') for f in ('ok', 'bad', 'warn', 'pattern', 'trick', 'eli5')] + [('ink', f + '-bg') for f in ('ok', 'bad', 'warn', 'pattern', 'trick', 'eli5')] + \
        [('accent', 'page'), ('accent', 'card'), ('accent', 'accent-soft'), ('ink', 'accent-soft'), ('accent-ink', 'accent'), ('rubric', 'page'), ('rubric', 'mist'),
         ('page', 'ok'), ('page', 'bad'), ('page', 'pattern'), ('cover-ink', 'cover'), ('cover-soft', 'cover')]


class Looks(unittest.TestCase):
    def test_contrast(self):
        low = []
        for look in build.LOOKS:
            for theme in ('light', 'dark'):
                t = tokens(look, theme)
                need = 7 if look == 'contrast' else 4.5
                extra = {'notebook': [('warn', 'sticky'), ('ink', 'sticky'), ('ok', 'sticky3'), ('ink', 'sticky3')], 'manual': [('tab-ink', 'tab')], 'library': [('title', 'page'), ('gold-hi', 'page')]}
                for f, b in [p for p in PAIRS if not ('cover' in p[1] and look != 'modern')] + extra.get(look, []):
                    r = ratio(t[f], t[b])
                    if r < need:
                        low.append(f'{look} {theme}: {f} {t[f]} on {b} {t[b]} is {r:.2f}, needs {need}')
        self.assertEqual(low, [], '\n' + '\n'.join(low))

    def test_build_and_browser_know_the_same_looks(self):
        js = (HERE / 'modes.js').read_text(encoding='utf-8')
        self.assertEqual(tuple(re.findall(r'(?m)^  (\w+): \{label:', js)), build.LOOKS)


if __name__ == '__main__':
    unittest.main()
