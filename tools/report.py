"""Сборщик интерактивного отчёта: из текста, таблиц и графиков plotly → одна HTML-страница.

Пример:
    from tools.report import Report
    r = Report('Нобелевские премии: кто, когда и почему', author='Аналитик Иван')
    r.text('Я исследовал 1036 премий с 1901 по 2026 год.')
    r.finding('Лауреаты становятся старше: в 1900-х средний возраст был 53, а в 2020-х — 67.')
    r.chart(fig)            # график plotly
    r.table(df.head(10))    # таблица pandas
    r.save()                # → docs/index.html (её можно открыть в браузере и опубликовать на GitHub Pages)

Страница открывается без интернета и без Python — её можно переслать родителям.
"""
from __future__ import annotations

import html
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

_CSS = """
:root{--bg:#fbfaf7;--fg:#1d1d1f;--muted:#5f6368;--card:#ffffff;--line:#e6e2da;--accent:#2f6fb5;--find:#fff6dc;--findline:#e3b341}
@media (prefers-color-scheme: dark){:root{--bg:#16171a;--fg:#ececec;--muted:#a3a3a3;--card:#1f2024;--line:#33353b;--accent:#7fb2ee;--find:#2d2817;--findline:#b8902f}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.6 -apple-system,"Segoe UI",Roboto,Arial,sans-serif}
main{max-width:920px;margin:0 auto;padding:32px 16px 64px}
header{border-bottom:1px solid var(--line);margin-bottom:24px;padding-bottom:16px}
h1{font-size:2rem;line-height:1.2;margin:0 0 8px}
h2{font-size:1.35rem;margin:36px 0 8px}
.meta{color:var(--muted);font-size:.95rem}
p{margin:10px 0}
.finding{background:var(--find);border-left:4px solid var(--findline);padding:12px 16px;border-radius:6px;margin:16px 0}
.finding b{display:block;font-size:.8rem;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.chart{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px;margin:16px 0;overflow-x:auto}
.caption{color:var(--muted);font-size:.9rem;margin:4px 8px 8px}
.tablewrap{overflow-x:auto;margin:16px 0}
table{border-collapse:collapse;font-size:.92rem;background:var(--card)}
th,td{border:1px solid var(--line);padding:6px 10px;text-align:left}
th{background:var(--bg)}
img{max-width:100%;height:auto;border-radius:8px}
footer{margin-top:48px;color:var(--muted);font-size:.85rem;border-top:1px solid var(--line);padding-top:12px}
"""


def _inline(text: str) -> str:
    """Экранирует HTML и поддерживает **жирный** и *курсив*."""
    t = html.escape(text)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'\*(.+?)\*', r'<em>\1</em>', t)
    return t


class Report:
    def __init__(self, title: str, author: str = '', subtitle: str = ''):
        self.title = title
        self.author = author
        self.subtitle = subtitle
        self._parts: list[str] = []
        self._plotly_included = False

    # ---------------------------------------------------------------- блоки
    def section(self, heading: str):
        """Заголовок раздела."""
        self._parts.append(f'<h2>{_inline(heading)}</h2>')
        return self

    def text(self, paragraph: str):
        """Абзац текста. Пустая строка внутри — новый абзац."""
        for p in str(paragraph).strip().split('\n\n'):
            self._parts.append(f'<p>{_inline(p.strip())}</p>')
        return self

    def finding(self, statement: str, label: str = 'Находка'):
        """Выделенный вывод — главное, что ты узнал из данных."""
        self._parts.append(f'<div class="finding"><b>{_inline(label)}</b>{_inline(statement)}</div>')
        return self

    def chart(self, fig, caption: str = ''):
        """Интерактивный график plotly (наведи мышку — увидишь подробности)."""
        include = 'inline' if not self._plotly_included else False
        self._plotly_included = True
        fig_html = fig.to_html(full_html=False, include_plotlyjs=include,
                               config={'displaylogo': False, 'responsive': True})
        cap = f'<div class="caption">{_inline(caption)}</div>' if caption else ''
        self._parts.append(f'<div class="chart">{fig_html}{cap}</div>')
        return self

    def table(self, df, caption: str = '', max_rows: int = 30):
        """Таблица pandas (показываются первые max_rows строк)."""
        t = df.head(max_rows).to_html(border=0, na_rep='—', float_format=lambda v: f'{v:,.2f}'.replace(',', ' '))
        cap = f'<div class="caption">{_inline(caption)}</div>' if caption else ''
        self._parts.append(f'<div class="tablewrap">{t}</div>{cap}')
        return self

    def image(self, path: str, caption: str = ''):
        """Картинка (например, график matplotlib, сохранённый через plt.savefig)."""
        import base64
        import mimetypes
        p = Path(path)
        mime = mimetypes.guess_type(p.name)[0] or 'image/png'
        data = base64.b64encode(p.read_bytes()).decode('ascii')
        cap = f'<div class="caption">{_inline(caption)}</div>' if caption else ''
        self._parts.append(f'<p><img src="data:{mime};base64,{data}" alt="{html.escape(caption)}"></p>{cap}')
        return self

    # ---------------------------------------------------------------- сохранение
    def to_html(self) -> str:
        meta = ' · '.join(x for x in [self.author, date.today().strftime('%d.%m.%Y')] if x)
        sub = f'<p class="meta">{_inline(self.subtitle)}</p>' if self.subtitle else ''
        body = '\n'.join(self._parts)
        return (
            '<!doctype html>\n<html lang="ru">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>{html.escape(self.title)}</title>\n<style>{_CSS}</style>\n</head>\n<body>\n<main>\n'
            f'<header><h1>{_inline(self.title)}</h1>{sub}<p class="meta">{html.escape(meta)}</p></header>\n'
            f'{body}\n<footer>Отчёт собран в Python (pandas + plotly). Данные и код — в репозитории автора.</footer>\n'
            '</main>\n</body>\n</html>\n'
        )

    def save(self, path: str | None = None) -> Path:
        """Сохраняет отчёт. По умолчанию — в docs/index.html (для GitHub Pages)."""
        out = Path(path) if path else ROOT / 'docs' / 'index.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(self.to_html(), encoding='utf-8')
        size = out.stat().st_size / 1_000_000
        print(f'💾 Отчёт сохранён: {out}  ({size:.1f} МБ). Открой его двойным щелчком — он работает в любом браузере.')
        return out
