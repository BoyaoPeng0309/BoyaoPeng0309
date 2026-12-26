"""Render a public GitHub contribution calendar with a touring car and a fading trail.

No API token is passed to the calendar endpoint. The road is decorative.
Each contribution cell keeps its original date and its public GitHub level.
"""
from collections import defaultdict
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import math
import sys
import time
from urllib.request import Request, urlopen

ACCOUNT = "BoyaoPeng0309"
URL = f"https://github.com/users/{ACCOUNT}/contributions"


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attributes):
        fields = dict(attributes)
        if tag == 'td' and 'data-date' in fields and 'data-level' in fields:
            day = date.fromisoformat(fields['data-date'])
            level = int(fields['data-level'])
            if level not in range(5):
                raise ValueError("Unknown contribution level")
            self.days[day] = level


def fetch():
    for delay in (0, 5, 20):
        time.sleep(delay)
        try:
            request = Request(URL, headers={"User-Agent": f"{ACCOUNT} public profile calendar"})
            with urlopen(request, timeout=30) as response:
                parser = Calendar()
                parser.feed(response.read().decode('utf-8'))
            days = parser.days
            if not 360 <= len(days) <= 378 or (max(days) - min(days)).days + 1 != len(days):
                raise ValueError("Incomplete public calendar")
            return days
        except (OSError, ValueError) as error:
            if delay == 20:
                raise
            print("Retrying calendar download:", error)


def course(weekly, weeks):
    # Anchor the road on the busiest date each week. Round the intervening
    # corners with cubic curves, adding scenic bends across gaps.
    anchors = []
    for w in range(weeks):
        if weekly[w]:
            level, row = max(weekly[w], key=lambda item: (item[0], -abs(item[1]-3)))
            anchors.append((w, row))
    intervals = [(-2, 3), *anchors, (weeks+1, 3)]
    route = []
    for (a, r), (b, s) in zip(intervals, intervals[1:]):
        route.append((a, r))
        if b-a >= 8:
            n = max(2, round((b-a)/5.4))
            for k in range(1, n):
                route.append((a+(b-a)*k/n, (1.4, 4.7, 2, 5, 1.1)[(len(route)-1) % 5]))
    route.append(intervals[-1])
    pts = [(19+24*x, 49+24*y) for x, y in route]
    d = f'M{pts[0][0]} {pts[0][1]}'
    for i, ((x, y), (u, v)) in enumerate(zip(pts, pts[1:])):
        r = (u-x)*.41
        d += f'C{x+r:.1f} {y:.1f} {u-r:.1f} {v:.1f} {u:.1f} {v:.1f}'
    return d


CAR = """<g stroke-linecap="round">
<rect x="-22" y="-10" width="49" height="25" rx="9" fill="#071a32" opacity=".24"/>
<rect x="-24" y="-11.5" width="48" height="23" rx="8" fill="#f8fafc" stroke="#23415b" stroke-width="1.8"/>
<path fill="#233a4c" d="M-17-7L-10-9H7L13-7Q16 0 13 7L7 9H-10L-17 7Z"/>
<rect x="-9.5" y="-7.5" width="16" height="15" rx="3" fill="#385368" stroke="#f9fbfe"/>
<path d="M-6-6L-1 6H4L-2-6Z" fill="#90aabe" opacity=".62"/>
<path d="M-22-7V-3M-22 3V7" stroke="#e04a37" stroke-width="2.5"/>
<path d="M21-7L22-4M21 7L22 4" stroke="#6ca7be" stroke-width="1.7"/>
<path d="M7-10V-13M7 10V13" stroke="#253f56" stroke-width="3"/>
</g>"""


def draw(days, animated, night):
    offset = min(days) - timedelta(days=(min(days).weekday()+1) % 7)
    weekly = defaultdict(list)
    weeks = (max(days)-offset).days//7+1
    width = 24*weeks+14
    cells = []
    months = []
    colors = (['#1f2c39','#115743','#13875c','#36b777','#92ecac'] if night else
              ['#e8eef3','#9be3bd','#52c688','#229861','#116644'])
    letters = '#a1b6c7' if night else '#51667a'
    for day, level in sorted(days.items()):
        w, row = divmod((day-offset).days, 7)
        if level:
            weekly[w].append((level, row))
        x, y = 19+24*w, 49+24*row
        if day.day == 1 and w < weeks-1:
            months.append(f'<text x="{x-9}" y="23">{day:%b}</text>')
        cells.append(f'<rect x="{x-9.5}" y="{y-9.5}" width="19" height="19" rx="4" fill="{colors[level]}"><title>{day} · {level}/4</title></rect>')
    curve = course(weekly, weeks)
    if animated:
        trace = f"""<g fill="none" stroke-linecap="round">
<path d="{curve}" pathLength="100" stroke="#499bdf" stroke-width="4" opacity=".21"/>
<path d="{curve}" pathLength="100" stroke="#438ed7" opacity=".43" stroke-dasharray="15 85" stroke-dashoffset="15" stroke-width="6"><animate attributeName="stroke-dashoffset" from="15" to="-85" dur="24s" repeatCount="indefinite"/></path>
<path d="{curve}" pathLength="100" stroke="#2377c2" stroke-dasharray="7 93" stroke-dashoffset="7" stroke-width="5"><animate attributeName="stroke-dashoffset" from="7" to="-93" dur="24s" repeatCount="indefinite"/></path>
</g><g>{CAR}<animateMotion path="{curve}" dur="24s" calcMode="paced" rotate="auto" repeatCount="indefinite"/></g>"""
    else:
        trace = ''
    title = f'{ACCOUNT} · Public GitHub contributions through {max(days)}'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="217" viewBox="0 0 {width} 217" role="img">'
            f'<title>{title}</title><g font-family="system-ui,sans-serif" font-size="18" fill="{letters}">'
            + ''.join(months) + '</g>' + ''.join(cells) + trace + '</svg>' + '\n')


def main(target):
    days = fetch()
    print(f'{len(days)} days through {max(days)}, {sum(v > 0 for v in days.values())} active days.')
    target.mkdir(parents=True, exist_ok=True)
    for night in (True, False):
        for animated in (True, False):
            name = 'drive' + ('-dark' if night else '') + ('' if animated else '-still') + '.svg'
            (target / name).write_text(draw(days, animated, night), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
