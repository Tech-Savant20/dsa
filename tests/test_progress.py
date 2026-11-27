from datetime import date
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET


spec = importlib.util.spec_from_file_location('progress', Path(__file__).resolve().parents[1] / 'scripts/update_progress.py')
tracker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tracker)


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'Test User')
        self.git('config', 'user.email', 'test@example.com')
        self.write('README.md', 'My intro\n' + tracker.START + '\nold\n' + tracker.END + '\nMy footer\n')

    def git(self, *args, env=None):
        import os
        return subprocess.check_output(['git', *args], cwd=self.root, text=True,
                                       env={**os.environ, **(env or {})}, stderr=subprocess.STDOUT)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')

    def commit(self, timestamp='2026-11-20T12:00:00+05:30'):
        self.git('add', '.')
        self.git('commit', '-qm', 'Practice update', env={'GIT_AUTHOR_DATE': timestamp, 'GIT_COMMITTER_DATE': timestamp})

    def test_only_tracked_topic_files_count(self):
        for name in ['Main.java', 'code.java', 'arrays/Sum.java', 'patterns/Stars.java', 'build/Generated.java', '.hidden/Ignore.java']:
            self.write(name, 'class Example {}')
        self.commit()
        self.write('arrays/Uncommitted.java', 'class Example {}')
        self.assertEqual(tracker.practice_files(self.root), ['arrays/Sum.java', 'patterns/Stars.java'])

    def test_timezone_edits_and_non_code_commits(self):
        self.write('arrays/Sum.java', 'class Sum {}')
        self.commit('2026-11-19T23:00:00+00:00')
        self.write('arrays/Sum.java', 'class Sum { int a; }')
        self.commit('2026-11-20T12:00:00+05:30')
        self.write('README.md', 'Changed intro\n' + tracker.START + '\nold\n' + tracker.END + '\nFooter\n')
        self.commit('2026-11-22T12:00:00+05:30')
        self.assertEqual(tracker.history(self.root, 'arrays/Sum.java', date(2026, 11, 27)), {date(2026, 11, 20)})

    def test_renamed_file_retains_earlier_practice(self):
        self.write('arrays/old.java', 'class Sum {}')
        self.commit('2026-11-19T12:00:00+05:30')
        self.git('mv', 'arrays/old.java', 'arrays/Sum.java')
        self.commit('2026-11-20T12:00:00+05:30')
        self.assertEqual(len(tracker.practice_files(self.root)), 1)
        self.assertIn(date(2026, 11, 19), tracker.history(self.root, 'arrays/Sum.java', date(2026, 11, 27)))

    def test_updates_are_repeatable_and_keep_surrounding_readme(self):
        self.write('arrays/Sum.java', 'class Sum {}')
        self.commit()
        tracker.update(self.root, date(2026, 11, 27))
        expected = {str(p.relative_to(self.root)): p.read_bytes()
                    for p in [self.root / 'README.md', *sorted((self.root / 'assets').glob('*.svg'))]}
        tracker.update(self.root, date(2026, 11, 27))
        self.assertEqual(expected, {name: (self.root / name).read_bytes() for name in expected})
        readme = (self.root / 'README.md').read_text(encoding='utf-8')
        self.assertTrue(readme.startswith('My intro\n'))
        self.assertTrue(readme.endswith('My footer\n'))
        self.assertIn('**1 practice file**', readme)
        for path in (self.root / 'assets').glob('*.svg'):
            ET.parse(path)

    def test_empty_repo_and_missing_markers(self):
        self.commit()
        tracker.update(self.root, date(2026, 11, 27))
        self.assertIn('**0 practice files**', (self.root / 'README.md').read_text())
        self.write('README.md', 'Manual text without markers')
        with self.assertRaises(ValueError):
            tracker.update(self.root, date(2026, 11, 27))

    def test_old_activity_does_not_inflate_last_thirty_days(self):
        section, activity = tracker.progress_section(['arrays/Sum.java'], {'arrays/Sum.java': {date(2025, 1, 1)}}, date(2026, 11, 27))
        self.assertIn('**0 active days in the last 30 days**', section)
        self.assertEqual(len(activity), 1)


if __name__ == '__main__':
    unittest.main()
