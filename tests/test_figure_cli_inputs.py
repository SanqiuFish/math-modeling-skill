"""Prevent successful empty directory audits and strict warning bypasses."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'tools/figure/scripts/check_figure.py'

class FigureCliInputTests(unittest.TestCase):
    def test_directory_is_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPT), directory, '--strict'], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b'[FAIL]', result.stdout)

    def test_strict_warning_and_explicit_svg(self):
        with tempfile.TemporaryDirectory() as directory:
            unknown = Path(directory) / 'figure.unknown'
            unknown.write_text('not an audited format', encoding='utf-8')
            result = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPT), str(unknown), '--strict'], capture_output=True)
            self.assertEqual(result.returncode, 2)
            svg = Path(directory) / 'figure.svg'
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><path d="M0 0L10 10"/></svg>', encoding='utf-8')
            result = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPT), str(svg), '--strict'], capture_output=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn(b'[PASS]', result.stdout)
