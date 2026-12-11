#!/usr/bin/env python3
"""Tests for v0.2.0 features: plk demo, --lang en mode, BibTeX importer, and arXiv helpers."""
from __future__ import annotations

import asyncio
import csv
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parents[1]


class V02FeatureTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory(prefix="plk_v02_")
        self.addCleanup(self.scratch.cleanup)
        self.tmp = Path(self.scratch.name)
        self.env = {**os.environ, "PYTHONPATH": str(KIT_ROOT), "PYTHONUTF8": "1"}

    def test_lang_en_outputs(self):
        from paper_library_kit.cli import main as plk_main

        proj = self.tmp / "proj_en"
        self.assertEqual(plk_main(["init", str(proj)]), 0)

        p1 = proj / "papers/architecture/ai_readable/E01_Demo_2025_Test"
        (p1 / "images").mkdir(parents=True, exist_ok=True)
        (p1 / "meta.yaml").write_text(
            'title: "Test Attention"\nauthors: "Doe"\nvenue: "ICLR"\nyear: 2025\ndoi: ""\npages: 1\n',
            encoding="utf-8",
        )
        (p1 / "E01_Demo_2025_Test.md").write_text("=== p.1 ===\n\nAchieves 12.5 ms latency.\n", encoding="utf-8")
        (proj / "papers/triage/ingest_e.tsv").write_text(
            "id\tfolder\tbatch\tdoi\tfirst_author\tyear\tvenue\ttitle\n"
            "E01\tpapers/architecture/ai_readable/E01_Demo_2025_Test\te#1\t\tDoe\t2025\tICLR\tTest Attention\n",
            encoding="utf-8",
        )
        bad_yaml = proj / "papers/triage/bad.yaml"
        bad_yaml.write_text(
            "- id: E01\n"
            "  relations: none[baseline]\n"
            "  cat: Arch\n"
            "  title_short: Test Attention\n"
            "  tier: core\n"
            "  blocks: architecture\n"
            "  process_v: ICLR\n"
            "  reason: test\n"
            "  symptoms: latency-overhead\n"
            "  problems: SYS-P01\n"
            "  core_a: 2\n"
            "  core_a_reason: test\n"
            "  highlight: test\n"
            "  use: test\n"
            "  infer: test\n"
            "  kn:\n"
            '    - v: "99.9 ms @ eval [p.1]"\n'
            '      src: "p.1"\n'
            '      q: "Missing fabricated quote."\n',
            encoding="utf-8",
        )
        r_cards = subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "--lang", "en", "cards", str(bad_yaml), "--ingest", "papers/triage/ingest_e.tsv"],
            cwd=proj, capture_output=True, text=True, encoding="utf-8", env=self.env,
        )
        self.assertNotEqual(r_cards.returncode, 0)
        self.assertIn("Quote not found", r_cards.stdout)

        r_check = subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "--lang", "en", "check", "papers/triage/core_tags.tsv"],
            cwd=proj, capture_output=True, text=True, encoding="utf-8", env=self.env,
        )
        self.assertEqual(r_check.returncode, 0, r_check.stderr)
        self.assertIn("Checked 0 row(s); errors: none", r_check.stdout)

        r_gap = subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "--lang", "en", "gap", "--all"],
            cwd=proj, capture_output=True, text=True, encoding="utf-8", env=self.env,
        )
        self.assertEqual(r_gap.returncode, 0, r_gap.stderr)
        self.assertIn("Problems x Library", r_gap.stdout)

    def test_bibtex_importer(self):
        from paper_library_kit.cli import main as plk_main

        proj = self.tmp / "proj_bib"
        self.assertEqual(plk_main(["init", str(proj)]), 0)
        bib = self.tmp / "refs.bib"
        bib.write_text(
            """@inproceedings{vaswani2017attention,
  author = {Vaswani, Ashish and Shazeer, Noam},
  title = {Attention Is {All} You Need},
  booktitle = {NeurIPS},
  year = {2017},
  eprint = {1706.03762}
}

@article{lewis2020rag,
  author = "Patrick Lewis and Ethan Perez",
  title = "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
  journal = "NeurIPS",
  year = "2020",
  doi = "https://doi.org/10.48550/arxiv.2005.11401"
}
""",
            encoding="utf-8",
        )
        res = subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "--lang", "en", "import-bib", str(bib), "--topic", "architecture"],
            cwd=proj, capture_output=True, text=True, encoding="utf-8", env=self.env,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("Imported 2 BibTeX entry(ies)", res.stdout)

        tsv = proj / "papers/triage/ingest_bib.tsv"
        self.assertTrue(tsv.is_file())
        with tsv.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["doi"], "10.48550/arxiv.1706.03762")
        self.assertEqual(rows[1]["first_author"], "Lewis")
        self.assertTrue((proj / rows[0]["folder"] / "meta.yaml").is_file())

        # Re-importing the same BibTeX deduplicates cleanly
        res2 = subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "--lang", "en", "import-bib", str(bib), "--topic", "architecture"],
            cwd=proj, capture_output=True, text=True, encoding="utf-8", env=self.env,
        )
        self.assertEqual(res2.returncode, 0, res2.stderr)
        self.assertIn("Imported 0 BibTeX entry(ies)", res2.stdout)

    def test_arxiv_helpers(self):
        sys.path.insert(0, str(KIT_ROOT / "papers/tools"))
        import ingest_pdf  # noqa: E402

        self.assertEqual(ingest_pdf.normalize_arxiv_id("https://arxiv.org/abs/2310.06770v2"), "2310.06770v2")
        self.assertEqual(ingest_pdf.normalize_arxiv_id("https://arxiv.org/pdf/2310.06770.pdf"), "2310.06770")
        self.assertEqual(ingest_pdf.normalize_arxiv_id("arXiv:1706.03762"), "1706.03762")
        with self.assertRaises(ValueError):
            ingest_pdf.normalize_arxiv_id("not-an-arxiv-id")

        atom = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2310.11511v1</id>
    <published>2023-10-17T17:00:00Z</published>
    <title>Self-RAG: Learning to Retrieve, Generate, and Critique</title>
    <author><name>Akari Asai</name></author>
    <author><name>Zeqiu Wu</name></author>
  </entry>
</feed>"""
        parsed = ingest_pdf.parse_arxiv_atom(atom)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["doi"], "10.48550/arxiv.2310.11511")
        self.assertEqual(parsed[0]["first_author"], "Asai")
        self.assertEqual(parsed[0]["year"], "2023")

    def test_cli_demo_command(self):
        demo_dir = self.tmp / "demo_ws"
        res = subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "--lang", "en", "demo", "--dir", str(demo_dir), "--no-graph"],
            cwd=self.tmp, capture_output=True, text=True, encoding="utf-8", env=self.env,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("Demo library ready at:", res.stdout)
        self.assertTrue((demo_dir / "papers/triage/core_tags.tsv").is_file())
        self.assertIn("SYS-P02", res.stdout)

        show_res = subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "--lang", "en", "show", "M03", "--json"],
            cwd=demo_dir, capture_output=True, text=True, encoding="utf-8", env=self.env,
        )
        self.assertEqual(show_res.returncode, 0, show_res.stderr)
        data = json.loads(show_res.stdout)
        self.assertEqual(data["id"], "M03")

        # Text-mode graph commands must work in both languages (regression: label() TypeError)
        for lang in ("en", "zh-TW"):
            for args in (["neighbors", "M01"], ["path", "T01", "M05"]):
                r = subprocess.run(
                    [sys.executable, "-m", "paper_library_kit.cli", "--lang", lang, *args],
                    cwd=demo_dir, capture_output=True, text=True, encoding="utf-8", env=self.env,
                )
                self.assertEqual(r.returncode, 0, f"{lang} {args}: {r.stderr}")
                self.assertIn("M0", r.stdout)

        tags = (demo_dir / "papers/triage/core_tags.tsv").read_text(encoding="utf-8").splitlines()[1:]
        self.assertEqual(len(tags), 16)
        self.assertFalse(any("[Abstract] [Abstract]" in t for t in tags))

        if importlib.util.find_spec("mcp") is not None:
            async def check_mcp_demo():
                from mcp import ClientSession
                from mcp.client.stdio import StdioServerParameters, stdio_client

                params = StdioServerParameters(
                    command=sys.executable,
                    args=["-m", "paper_library_kit.cli", "mcp", "--demo", "--project-dir", str(demo_dir)],
                    cwd=self.tmp,
                    env=self.env,
                )
                async with (
                    stdio_client(params) as (reader, writer),
                    ClientSession(reader, writer, read_timeout_seconds=10) as client,
                ):
                    await client.initialize()
                    r = await client.call_tool("show", {"paper_id": "M03"})
                    self.assertFalse(r.is_error, r.content)
                    self.assertEqual(r.structured_content["result"]["id"], "M03")

            asyncio.run(check_mcp_demo())

    def test_evo_graph_bilingual_toggle(self):
        demo_dir = self.tmp / "demo_graph_ws"
        res = subprocess.run(
            [sys.executable, "-m", "paper_library_kit.cli", "--lang", "en", "demo", "--dir", str(demo_dir)],
            cwd=self.tmp, capture_output=True, text=True, encoding="utf-8", env=self.env,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        html_path = demo_dir / "papers/triage/evo_graph.html"
        self.assertTrue(html_path.is_file(), "evo_graph.html should be generated by plk demo")
        html = html_path.read_text(encoding="utf-8")
        self.assertIn('id="langsw"', html)
        self.assertIn('data-lang="en"', html)
        self.assertIn('data-lang="zh"', html)
        self.assertIn("function detectLang()", html)
        self.assertIn("const THEME_EN", html)


if __name__ == "__main__":
    unittest.main()
