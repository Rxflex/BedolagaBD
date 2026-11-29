# -*- coding: utf-8 -*-
"""Календарь хронологии: сетка Пн–Вс по каждому месяцу с числом вех за день.

Генерируется из docs/08-хронология/ГГГГ-ММ.md → docs/08-хронология/календарь.md.
Руками не править. Вызывается из build_nav.py (до навигации), отдельно:
    python _tools/build_calendar.py
"""
import calendar
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kb_lib import MONTH_RU, ROOT, slug  # noqa: E402

DIR = os.path.join(ROOT, 'docs', '08-хронология')
OUT = os.path.join(DIR, 'календарь.md')
EVENT = re.compile(r'^- \*\*(\d{4})-(\d{2})(?:-(\d{2}))?\*\*')
WEEK = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
SHORT = ['янв', 'фев', 'мар', 'апр', 'май', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек']


def plural(k, one, few, many):
    if k % 10 == 1 and k % 100 != 11:
        return one
    return few if 2 <= k % 10 <= 4 and not 12 <= k % 100 <= 14 else many


def collect():
    """{(год, месяц): (Counter по дням, вех без дня)}"""
    out = {}
    for name in sorted(os.listdir(DIR)):
        m = re.match(r'^(\d{4})-(\d{2})\.md$', name)
        if not m:
            continue
        days, undated = Counter(), 0
        for line in open(os.path.join(DIR, name), encoding='utf-8'):
            e = EVENT.match(line)
            if not e:
                continue
            if e.group(3):
                days[int(e.group(3))] += 1
            else:
                undated += 1
        out[(int(m.group(1)), int(m.group(2)))] = (days, undated)
    return out


def month_title(y, m):
    return '%s %d' % (MONTH_RU['%02d' % m].capitalize(), y)


def render(data):
    used = {}
    anchors = {}
    # якоря считаем в том же порядке, в каком идут заголовки
    for y in sorted({y for y, _ in data}, reverse=True):
        slug(str(y), used)
        for (yy, m) in sorted((k for k in data if k[0] == y), reverse=True):
            anchors[(yy, m)] = slug(month_title(yy, m), used)

    total = sum(sum(d.values()) + u for d, u in data.values())
    lines = ['# Календарь', '',
             'Все %d %s хронологии на сетке по дням. Число под датой — сколько вех в этот день; '
             'ссылка ведёт в файл месяца. Свежие месяцы сверху.' % (total, plural(total, 'веха', 'вехи', 'вех')), '',
             '## Обзор', '',
             '| Год | ' + ' | '.join(SHORT) + ' |',
             '|---|' + '---:|' * 12]
    for y in sorted({y for y, _ in data}, reverse=True):
        row = []
        for m in range(1, 13):
            if (y, m) in data:
                d, u = data[(y, m)]
                row.append('[%d](#%s)' % (sum(d.values()) + u, anchors[(y, m)]))
            else:
                row.append('')
        lines.append('| **%d** | %s |' % (y, ' | '.join(row)))
    lines.append('')

    for y in sorted({y for y, _ in data}, reverse=True):
        lines += ['## %d' % y, '']
        for (yy, m) in sorted((k for k in data if k[0] == y), reverse=True):
            days, undated = data[(yy, m)]
            file = '%d-%02d.md' % (yy, m)
            n = sum(days.values()) + undated
            top = max(days.values()) if days else 0
            lines += ['### %s' % month_title(yy, m), '',
                      '[%d %s →](%s)' % (n, plural(n, 'веха', 'вехи', 'вех'), file)
                      + ('' if not undated else ' · без точного дня: %d' % undated), '',
                      '| ' + ' | '.join(WEEK) + ' |', '|' + ':---:|' * 7]
            for week in calendar.Calendar().monthdayscalendar(yy, m):
                cells = []
                for day in week:
                    if not day:
                        cells.append('')
                    elif days[day]:
                        c = days[day]
                        # самые насыщенные дни месяца — жирным
                        num = '**%d**' % day if top >= 5 and c * 4 >= top * 3 else str(day)
                        cells.append('[%s](%s)<br><sub>%d</sub>' % (num, file, c))
                    else:
                        cells.append('<sub>%d</sub>' % day)
                lines.append('| ' + ' | '.join(cells) + ' |')
            lines.append('')
    return '\n'.join(lines).rstrip() + '\n'


def main():
    data = collect()
    text = render(data)
    old = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
    # шапку/подвал KB:* дописывает build_nav — сравниваем без них
    body = re.sub(r'<!-- KB:(\w+) -->.*?<!-- /KB:\1 -->\n?', '', old, flags=re.S)
    if re.sub(r'\s+', ' ', body).strip() != re.sub(r'\s+', ' ', text).strip():
        open(OUT, 'w', encoding='utf-8', newline='\n').write(text)
        print('обновлено: %s (%d месяцев)' % (os.path.relpath(OUT, ROOT), len(data)))


if __name__ == '__main__':
    main()
