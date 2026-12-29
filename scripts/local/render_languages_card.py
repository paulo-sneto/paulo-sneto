#!/usr/bin/env python3
"""Gera o SVG do card de linguagens (tema escuro).

Entrada (stdin): uma linha por linguagem, no formato "Linguagem<TAB>linhas".
Saída (stdout): o SVG.
Teste: python3 render_languages_card.py --self-test
"""
import html
import sys
import unittest
import xml.dom.minidom

COLORS = {
    "PHP": "#777BB4", "Blade": "#F7523F", "Vue": "#41B883", "JavaScript": "#F1E05A",
    "TypeScript": "#3178C6", "SQL": "#E38C00", "YAML": "#CB171E", "JSON": "#8BC34A",
    "Markdown": "#083FA1", "Shell": "#89E051",
}
FALLBACK = "#8B949E"
THEME = dict(bg="#0d1117", bd="#30363d", title="#58a6ff", txt="#c9d1d9", muted="#8b949e", val="#f0f6fc")
MAX_ROWS = 6


def parse(text):
    """Soma linhas por linguagem, ordena e agrupa o excedente em 'Outras'."""
    data = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        lang, n = line.rsplit("\t", 1)
        data[lang.strip()] = data.get(lang.strip(), 0) + int(n)
    items = sorted(((l, n) for l, n in data.items() if n > 0), key=lambda x: (-x[1], x[0]))
    if len(items) > MAX_ROWS:
        rest = sum(n for _, n in items[MAX_ROWS - 1:])
        items = items[:MAX_ROWS - 1] + [("Outras", rest)]
    return items


def br(n):
    return f"{n:,}".replace(",", ".")


def render(items):
    total = sum(n for _, n in items)
    t, w, x0 = THEME, 420, 24
    bw = w - 2 * x0
    h = 96 + 26 * len(items) + 30

    # Barra empilhada; fatias pequenas ganham largura mínima para continuarem visíveis
    widths = [max(4.0, bw * n / total) for _, n in items]
    widths[0] -= sum(widths) - bw
    segs, x = [], float(x0)
    for (lang, _), wd in zip(items, widths):
        segs.append(f'<rect x="{x:.1f}" y="56" width="{wd:.1f}" height="10" fill="{COLORS.get(lang, FALLBACK)}"/>')
        x += wd

    rows = []
    for i, (lang, n) in enumerate(items):
        y = 100 + 26 * i
        rows.append(
            f'<circle cx="{x0 + 5}" cy="{y - 4}" r="5" fill="{COLORS.get(lang, FALLBACK)}"/>'
            f'<text x="{x0 + 18}" y="{y}" class="lbl">{html.escape(lang)}</text>'
            f'<text x="{w - 110}" y="{y}" class="mut" text-anchor="end">{br(n)} linhas</text>'
            f'<text x="{w - 24}" y="{y}" class="val" text-anchor="end">{100 * n / total:.1f}%</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Linguagens nos meus commits">
<style>.t{{font:600 16px 'Segoe UI',Ubuntu,sans-serif;fill:{t["title"]}}}.lbl{{font:400 13px 'Segoe UI',Ubuntu,sans-serif;fill:{t["txt"]}}}.val{{font:700 13px 'Segoe UI',Ubuntu,sans-serif;fill:{t["val"]}}}.mut{{font:400 12px 'Segoe UI',Ubuntu,sans-serif;fill:{t["muted"]}}}.f{{font:400 11px 'Segoe UI',Ubuntu,sans-serif;fill:{t["muted"]}}}</style>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="6" fill="{t["bg"]}" stroke="{t["bd"]}"/>
<text x="24" y="36" class="t">Linguagens nos meus commits</text>
<clipPath id="r"><rect x="{x0}" y="56" width="{bw}" height="10" rx="5"/></clipPath>
<g clip-path="url(#r)">{"".join(segs)}</g>
{"".join(rows)}
<text x="24" y="{h - 14}" class="f">{br(total)} linhas alteradas · inclui repositórios privados</text>
</svg>
'''


class Tests(unittest.TestCase):
    def test_ordena_e_soma(self):
        self.assertEqual(parse("Vue\t9\nPHP\t5000\nPHP\t354\nBlade\t16\n"),
                         [("PHP", 5354), ("Blade", 16), ("Vue", 9)])

    def test_agrupa_excedente_em_outras(self):
        items = parse("".join(f"L{i}\t{10 - i}\n" for i in range(8)))
        self.assertEqual(len(items), MAX_ROWS)
        self.assertEqual(items[-1], ("Outras", 5 + 4 + 3))

    def test_svg_valido_e_porcentagens(self):
        svg = render(parse("PHP\t5354\nBlade\t16\nVue\t9\n"))
        xml.dom.minidom.parseString(svg)
        for esperado in ("99.5%", "0.3%", "0.2%", "5.379 linhas alteradas"):
            self.assertIn(esperado, svg)

    def test_ignora_zeros_e_linhas_vazias(self):
        self.assertEqual(parse("\nPHP\t10\nJSON\t0\n"), [("PHP", 10)])


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.argv.remove("--self-test")
        unittest.main(verbosity=2)
    items = parse(sys.stdin.read())
    if not items:
        sys.exit("nenhuma linguagem na entrada")
    sys.stdout.write(render(items))
