#!/usr/bin/env python3
"""Regression test: papers whose year is "n.d." (or blank) must not crash find_paper search."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parents[1]
TOOLS = KIT_ROOT / "papers" / "tools"


class YearNdTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="plk_nd_"))
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(KIT_ROOT)
        self.env["PYTHONUTF8"] = "1"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_year_helpers(self):
        sys.path.insert(0, str(TOOLS))
        import lib_config as cfg  # noqa: E402

        self.assertIsNone(cfg.year_int("n.d."))
        self.assertIsNone(cfg.year_int(""))
        self.assertIsNone(cfg.year_int(None))
        self.assertEqual(cfg.year_int("2019"), 2019)
        self.assertEqual(cfg.year_int(" 2019a"), 2019)
        self.assertEqual(sorted(["n.d.", "2019", "", "2021"], key=cfg.year_desc), ["2021", "2019", "n.d.", ""])

    def test_search_with_nd_year(self):
        demo_dir = self.tmp / "demo_nd"
        subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "demo", "--dir", str(demo_dir), "--no-graph"],
            cwd=self.tmp, capture_output=True, text=True, check=True, env=self.env,
        )
        rows = [("N01", "n.d."), ("N02", "2020"), ("N03", ""), ("N04", "2023")]
        with open(demo_dir / "papers/triage/triage.tsv", "a", encoding="utf-8") as f:
            for pid, year in rows:
                folder = f"papers/architecture/ai_readable/{pid}_Datasheet"
                p = demo_dir / folder
                p.mkdir(parents=True, exist_ok=True)
                (p / f"{pid}_Datasheet.md").write_text("=== p.1 ===\nzzradhard buck controller datasheet.\n", encoding="utf-8")
                f.write(f"{pid}\t{folder}\t{year}\tzzradhard POL datasheet\tcore\tarchitecture\t-\treason\tsummary\t\t\n")

        res = subprocess.run(
            [sys.executable, "papers/tools/find_paper.py", "--lang", "en", "search", "zzradhard", "--json"],
            cwd=demo_dir, capture_output=True, text=True, env=self.env,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        results = json.loads(res.stdout)["results"]
        self.assertEqual([r["id"] for r in results], ["N04", "N02", "N01", "N03"])
        self.assertEqual(results[2]["year"], "n.d.")  # displayed as-is

        ft = subprocess.run(
            [sys.executable, "papers/tools/find_paper.py", "--lang", "en", "search", "--fulltext", "zzradhard", "--json"],
            cwd=demo_dir, capture_output=True, text=True, env=self.env,
        )
        self.assertEqual(ft.returncode, 0, ft.stderr)
        self.assertEqual([r["id"] for r in json.loads(ft.stdout)], ["N04", "N02", "N01", "N03"])


if __name__ == "__main__":
    unittest.main()
