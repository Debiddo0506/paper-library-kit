#!/usr/bin/env python3
"""Tests for BM25 fulltext ranking (#5), Obsidian vault exporter (#9), and agent adapters (#10)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parents[1]


class V03FeatureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="plk_v03_"))
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(KIT_ROOT)
        self.env["PYTHONUTF8"] = "1"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_fulltext_bm25_ranking(self):
        demo_dir = self.tmp / "demo_bm25"
        subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "demo", "--dir", str(demo_dir), "--no-graph"],
            cwd=self.tmp, capture_output=True, text=True, check=True, env=self.env,
        )
        # Add two synthetic fulltext markdown files comparing IDF & length normalization
        p_long = demo_dir / "papers/architecture/ai_readable/B01_Long_2024"
        p_long.mkdir(parents=True, exist_ok=True)
        (p_long / "B01_Long_2024.md").write_text(
            "=== p.1 ===\nattention " + " ".join(["padding"] * 400) + "\n",
            encoding="utf-8",
        )
        p_focused = demo_dir / "papers/algorithms/ai_readable/B02_Focused_2024"
        p_focused.mkdir(parents=True, exist_ok=True)
        (p_focused / "B02_Focused_2024.md").write_text(
            "=== p.1 ===\nattention watermarking verification benchmark.\n",
            encoding="utf-8",
        )
        with open(demo_dir / "papers/triage/triage.tsv", "a", encoding="utf-8") as f:
            f.write("B01\tpapers/architecture/ai_readable/B01_Long_2024\t2024\tLong Paper\tcore\tarchitecture\t-\treason\tsummary\t\t\n")
            f.write("B02\tpapers/algorithms/ai_readable/B02_Focused_2024\t2024\tFocused Watermark\tcore\talgorithm\t-\treason\tsummary\t\t\n")

        res = subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "--lang", "en", "search", "--fulltext", "attention", "watermarking", "--json"],
            cwd=demo_dir, capture_output=True, text=True, check=True, env=self.env,
        )
        rows = json.loads(res.stdout)
        self.assertGreaterEqual(len(rows), 2)
        self.assertIn("bm25_score", rows[0])
        self.assertEqual(rows[0]["id"], "B02")
        self.assertGreater(rows[0]["bm25_score"], rows[1]["bm25_score"])

    def test_export_obsidian_vault(self):
        demo_dir = self.tmp / "demo_obsidian"
        subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "demo", "--dir", str(demo_dir), "--no-graph"],
            cwd=self.tmp, capture_output=True, text=True, check=True, env=self.env,
        )
        vault_dir = self.tmp / "my_vault"
        res = subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "--lang", "en", "export-obsidian", "--out", str(vault_dir)],
            cwd=demo_dir, capture_output=True, text=True, check=True, env=self.env,
        )
        self.assertIn("Obsidian vault exported", res.stdout)
        self.assertTrue((vault_dir / "00_Library_Index.md").is_file())
        self.assertTrue((vault_dir / "Problems" / "SYS-P01.md").is_file())
        m03 = vault_dir / "Papers" / "M03.md"
        self.assertTrue(m03.is_file())
        txt = m03.read_text(encoding="utf-8")
        self.assertIn("tags:", txt)
        self.assertIn("[[T02]]", txt)
        self.assertIn("[[M02]]", txt)
        self.assertIn("[[M04]]", txt)
        self.assertIn("[[M05]]", txt)
        self.assertIn("[[SYS-P02]]", txt)
        prob_txt = (vault_dir / "Problems" / "SYS-P02.md").read_text(encoding="utf-8")
        self.assertIn("[[M03]]", prob_txt)

    def test_agent_rule_adapters(self):
        proj_init = self.tmp / "proj_init_agents"
        res1 = subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "init", str(proj_init), "--agents", "cursor,codex"],
            cwd=self.tmp, capture_output=True, text=True, check=True, env=self.env,
        )
        self.assertEqual(res1.returncode, 0)
        self.assertTrue((proj_init / ".cursorrules").is_file())
        self.assertTrue((proj_init / ".cursor/rules/paper-library.mdc").is_file())
        self.assertTrue((proj_init / "AGENTS.md").is_file())
        self.assertFalse((proj_init / ".windsurfrules").exists())

        proj_all = self.tmp / "proj_cmd_agents"
        res2 = subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "agents", "all", "--dir", str(proj_all)],
            cwd=self.tmp, capture_output=True, text=True, check=True, env=self.env,
        )
        self.assertEqual(res2.returncode, 0)
        self.assertTrue((proj_all / ".cursorrules").is_file())
        self.assertTrue((proj_all / ".cursor/rules/paper-library.mdc").is_file())
        self.assertTrue((proj_all / ".windsurfrules").is_file())
        self.assertTrue((proj_all / ".windsurf/rules/paper-library.md").is_file())
        self.assertTrue((proj_all / "AGENTS.md").is_file())
        agents_txt = (proj_all / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("plk --lang en search --text", agents_txt)
        self.assertIn("«", agents_txt)

    def test_quote_find_helper(self):
        demo_dir = self.tmp / "demo_qf"
        subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "demo", "--dir", str(demo_dir), "--no-graph"],
            cwd=self.tmp, capture_output=True, text=True, check=True, env=self.env,
        )
        res = subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "--lang", "en", "quote-find", "M03", "7B and 13B parameters", "--json"],
            cwd=demo_dir, capture_output=True, text=True, check=True, env=self.env,
        )
        data = json.loads(res.stdout)
        self.assertEqual(data["id"], "M03")
        self.assertTrue(data["matches"])
        m = data["matches"][0]
        self.assertEqual(m["page"], 1)
        self.assertIn("«", m["formatted"])
        self.assertIn("7B and 13B parameters", m["quote"])

    def test_domain_presets(self):
        for preset, expected_topic, prob_prefix in (
            ("ml_llm", "inference", "ML-P01"),
            ("analog_power", "gate_drivers", "PWR-P01"),
            ("bioinfo", "single_cell", "BIO-P01"),
        ):
            proj = self.tmp / f"proj_{preset}"
            res = subprocess.run(
                [sys.executable, "-m", "paper_library_kit.cli", "init", str(proj), "--preset", preset],
                cwd=self.tmp, capture_output=True, text=True, check=True, env=self.env,
            )
            self.assertIn(f"Applied domain preset '{preset}'", res.stdout)
            self.assertTrue((proj / "papers" / expected_topic / "ai_readable" / "00_CATALOG_INDEX.md").is_file())
            prob_txt = (proj / "docs" / "research_problems.md").read_text(encoding="utf-8")
            self.assertIn(prob_prefix, prob_txt)


if __name__ == "__main__":
    unittest.main()
