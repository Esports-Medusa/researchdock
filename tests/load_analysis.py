"""Exact committed reservation trace and Docker interval analysis, never polling peaks."""
from collections import Counter
from datetime import datetime, timezone
import html
import re


def engine_ns(value):
    match = re.fullmatch(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{1,9}))?Z', value)
    if not match:
        raise ValueError('unexpected Engine timestamp')
    seconds = int(datetime.fromisoformat(match[1]).replace(tzinfo=timezone.utc).timestamp())
    return seconds * 1_000_000_000 + int((match[2] or '').ljust(9, '0'))


def execution_curve(intervals):
    events = []
    for attempt, value in intervals.items():
        start, end = engine_ns(value['started_at']), engine_ns(value['finished_at'])
        if end <= start:
            raise ValueError('invalid execution interval')
        events.extend([(start, 1, attempt), (end, -1, attempt)])
    active = set()
    rows = []
    for at, delta, attempt in sorted(events):  # Exit before start at equal time: half-open intervals.
        if delta == 1:
            if attempt in active:
                raise ValueError('duplicate execution')
            active.add(attempt)
        else:
            active.remove(attempt)
        rows.append(dict(engine_ns=at, executing=len(active), attempt_id=attempt, delta=delta))
    return rows, max((row['executing'] for row in rows), default=0)


def reservation_peaks(rows, node):
    peaks = dict(attempts=0, cpu=0, memory_mb=0)
    last = 0
    for row in rows:
        assert row['seq'] > last
        last = row['seq']
        held = row['holdings']
        assert len({a['id'] for a in held}) == len(held)
        assert all(a['state'] in ('RUNNING', 'UNKNOWN') for a in held)
        assert row['charged'] == len(held)
        assert row['cpu'] == sum(a['cpu'] for a in held)
        assert row['memory_mb'] == sum(a['memory_mb'] for a in held)
        assert max(Counter(a['owner'] for a in held).values(), default=0) <= node['user_limit']
        assert row['charged'] <= 2 and row['cpu'] <= node['cpu'] and row['memory_mb'] <= node['memory_mb']
        peaks = {k:max(peaks[k], row['charged' if k == 'attempts' else k]) for k in peaks}
    return peaks


def curve_svg(rows):
    panels = [('charged', 2, 'Held attempts'), ('cpu', 2, 'Reserved CPU'), ('memory_mb', 512, 'Reserved MiB')]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="920" height="560" viewBox="0 0 920 560">',
           '<rect width="920" height="560" fill="white"/>',
           '<text x="50" y="26" font-family="sans-serif" font-size="18">Reservation curve: node-locked committed transaction trace</text>']
    maximum = max((r['seq'] for r in rows), default=1)
    for index, (key, cap, title) in enumerate(panels):
        top = 65 + 145 * index
        svg.append(f'<text x="50" y="{top}" font-family="sans-serif" font-size="14">{html.escape(title)} (limit {cap})</text>')
        svg.append(f'<path d="M 60 {top+105} H 875 M 60 {top+105} V {top+10}" fill="none" stroke="#999"/>')
        points = [(60, top+105)]
        previous = 0
        for row in rows:
            x = 60 + 815 * row['seq'] / maximum
            points.extend([(x, top+105-90*previous/cap), (x, top+105-90*row[key]/cap)])
            previous = row[key]
        svg.append('<polyline fill="none" stroke="#16766c" stroke-width="2" points="' +
                   ' '.join(f'{x:.2f},{y:.2f}' for x,y in points) + '"/>')
    svg.append('<text x="60" y="530" font-family="sans-serif" font-size="13">X: ordered committed mutation sequence. Allocations, not sampled hardware utilization.</text></svg>')
    return '\n'.join(svg)
