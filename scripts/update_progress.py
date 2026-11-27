"""Refresh README progress and activity SVGs from tracked Java files and Git history."""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path, PurePosixPath
import subprocess
from urllib.parse import quote


IST = timezone(timedelta(hours=5, minutes=30))
START = '<!-- dsa-progress:start -->'
END = '<!-- dsa-progress:end -->'
EXCLUDED_DIRS = {'bin', 'build', 'out', 'target', 'node_modules'}


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(
        ['git', '-c', f'safe.directory={root.as_posix()}', *args],
        cwd=root, encoding='utf-8', errors='replace',
    )


def practice_files(root: Path) -> list[str]:
    paths = git(root, 'ls-files', '-z', '--', '*.java').split('\0')
    return sorted(
        path for path in paths
        if path and len(PurePosixPath(path).parts) > 1
        and not any(part.startswith('.') or part in EXCLUDED_DIRS
                    for part in PurePosixPath(path).parts[:-1])
        and (root / path).is_file()
    )


def history(root: Path, path: str, today: date) -> set[date]:
    dates = set()
    for timestamp in git(root, 'log', '--follow', '--format=%aI', '--', path).splitlines():
        day = datetime.fromisoformat(timestamp).astimezone(IST).date()
        if day <= today:
            dates.add(day)
    return dates


def activity_svg(activity: dict[date, set[str]], today: date, dark: bool) -> str:
    colors = (['#161b22', '#0e4429', '#006d32', '#26a641', '#39d353'] if dark
              else ['#ebedf0', '#9be9a8', '#40c463', '#30a14e', '#216e39'])
    text = '#9198a1' if dark else '#59636e'
    week_start = today - timedelta(days=(today.weekday() + 1) % 7)
    start = week_start - timedelta(weeks=25)
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="568" height="172" viewBox="0 0 568 172" role="img" aria-labelledby="title desc">',
        '<title id="title">DSA practice activity</title>',
        '<desc id="desc">26 weeks of activity from changes to Java practice files. Dates use India time.</desc>',
        '<style>text{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;font-size:11px;fill:' + text + '}</style>',
    ]
    for row, label in [(1, 'Mon'), (3, 'Wed'), (5, 'Fri')]:
        parts.append(f'<text x="0" y="{35 + row * 17}">{label}</text>')
    previous_month = None
    for week in range(26):
        day0 = start + timedelta(weeks=week)
        x = 35 + week * 20
        if day0.month != previous_month:
            parts.append(f'<text x="{x}" y="13">{day0.strftime("%b")}</text>')
            previous_month = day0.month
        for row in range(7):
            day = day0 + timedelta(days=row)
            if day > today:
                continue
            count = len(activity.get(day, set()))
            color = colors[min(count, 4)]
            description = f'{day.isoformat()}: {count} practice file' + ('' if count == 1 else 's') + ' updated'
            parts.append(f'<rect x="{x}" y="{23 + row * 17}" width="14" height="14" rx="3" fill="{color}"><title>{escape(description)}</title></rect>')
    parts.append('<text x="35" y="162">Less</text>')
    for index, color in enumerate(colors):
        parts.append(f'<rect x="{68 + index * 17}" y="151" width="12" height="12" rx="2" fill="{color}"/>')
    parts.append('<text x="160" y="162">More</text>')
    parts.append('</svg>\n')
    return '\n'.join(parts)


def display_topic(topic: str) -> str:
    return topic.replace('_', ' ').replace('-', ' ').title().replace('|', '&#124;')


def progress_section(files: list[str], histories: dict[str, set[date]], today: date) -> tuple[str, dict[date, set[str]]]:
    topics: dict[str, list[str]] = defaultdict(list)
    activity: dict[date, set[str]] = defaultdict(set)
    for path in files:
        topics[PurePosixPath(path).parts[0]].append(path)
        for day in histories[path]:
            activity[day].add(path)
    month_start = today - timedelta(days=29)
    active_days = sum(month_start <= day <= today for day in activity)
    lines = [
        '### Progress', '',
        f'**{len(files)} practice file{"" if len(files) == 1 else "s"}** · '
        f'**{len(topics)} topic{"" if len(topics) == 1 else "s"}** · '
        f'**{active_days} active day{"" if active_days == 1 else "s"} in the last 30 days**', '',
        '<picture>',
        '  <source media="(prefers-color-scheme: dark)" srcset="assets/dsa-activity-dark.svg" />',
        '  <source media="(prefers-color-scheme: light)" srcset="assets/dsa-activity.svg" />',
        '  <img alt="DSA practice activity over the last 26 weeks" src="assets/dsa-activity.svg" width="100%" />',
        '</picture>', '',
        '| Topic | Practice files | Last practised |',
        '| --- | ---: | --- |',
    ]
    for topic, paths in sorted(topics.items()):
        days = set().union(*(histories[path] for path in paths))
        latest = max(days).isoformat() if days else 'No code commits yet'
        lines.append(f'| [{display_topic(topic)}]({quote(topic, safe="")}/) | {len(paths)} | {latest} |')
    if not files:
        lines.append('| Add a Java file in a topic folder to start | 0 | — |')
    lines += ['', '<details>', '<summary>Browse practice files</summary>', '']
    for topic, paths in sorted(topics.items()):
        lines += [f'**{display_topic(topic)}**', '']
        for path in paths:
            name = PurePosixPath(path).stem.replace('|', '&#124;').replace('[', '\\[').replace(']', '\\]')
            lines.append(f'- [{name}]({quote(path, safe="/")})')
        lines.append('')
    lines += ['</details>']
    return '\n'.join(lines), activity


def update(root: Path, today: date) -> None:
    readme_path = root / 'README.md'
    readme = readme_path.read_text(encoding='utf-8')
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError('README must contain exactly one pair of DSA progress markers.')
    before, rest = readme.split(START, 1)
    _, after = rest.split(END, 1)
    files = practice_files(root)
    histories = {path: history(root, path, today) for path in files}
    section, activity = progress_section(files, histories, today)
    readme_path.write_text(before + START + '\n' + section + '\n' + END + after, encoding='utf-8')
    assets = root / 'assets'
    assets.mkdir(exist_ok=True)
    for dark, filename in [(False, 'dsa-activity.svg'), (True, 'dsa-activity-dark.svg')]:
        (assets / filename).write_text(activity_svg(activity, today, dark), encoding='utf-8')
    print(f'Updated tracker: {len(files)} practice files, {len({PurePosixPath(p).parts[0] for p in files})} topics.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--today', type=date.fromisoformat, default=datetime.now(IST).date())
    args = parser.parse_args()
    update(args.root.resolve(), args.today)
