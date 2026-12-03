#!/usr/bin/env python3
"""Unit and end-to-end integration tests for paper-library-kit."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parents[1]


class PaperLibraryKitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="plk_test_"))
        for item in KIT_ROOT.iterdir():
            if item.name in (".git", "tests", "examples", ".github", "__pycache__"):
                continue
            dst = self.tmp / item.name
            if item.is_dir():
                shutil.copytree(item, dst)
            else:
                shutil.copy2(item, dst)
        cfg_path = self.tmp / "config" / "paper_config.yaml"
        txt = cfg_path.read_text(encoding="utf-8")
        archive = (self.tmp / "pdf_archive").as_posix()  # forward slashes: safe inside YAML double quotes
        txt = txt.replace("~/Desktop/my_papers_pdf", archive)
        txt = txt.replace(r"C:\\Users\\YourName\\Desktop\\my_papers_pdf", archive)
        cfg_path.write_text(txt, encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cmd(self, *args, check=True, stdin_text=None, env_extra=None):
        env = os.environ.copy()
        if env_extra:
            env.update(env_extra)
        env["PYTHONUTF8"] = "1"
        r = subprocess.run(
            [sys.executable, *args],
            cwd=self.tmp,
            input=stdin_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
        )
        if check and r.returncode != 0:
            self.fail(f"{args} exited {r.returncode}\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}")
        return r

    def _seed_two_papers(self):
        self.run_cmd("init_library.py")
        p1 = self.tmp / "papers/architecture/ai_readable/A01_Vaswani_NeurIPS2017_Attention"
        (p1 / "images").mkdir(parents=True, exist_ok=True)
        (p1 / "meta.yaml").write_text(
            'title: "Attention Is All You Need"\nauthors: "Vaswani et al."\nvenue: "NeurIPS"\n'
            'year: 2017\ndoi: "10.48550/arxiv.1706.03762"\npages: 1\npdf_file: "A01.pdf"\n'
            'pdf_sha256: "0000"\npdf_location: "architecture/pdf/A01.pdf"\n',
            encoding="utf-8",
        )
        (p1 / "A01_Vaswani_NeurIPS2017_Attention.md").write_text(
            "=== p.1 ===\n\nOur big model achieves 28.4 BLEU on the WMT 2014 English-to-German translation task.\n",
            encoding="utf-8",
        )

        p2 = self.tmp / "papers/algorithms/ai_readable/A02_Dao_NeurIPS2022_FlashAttention"
        (p2 / "images").mkdir(parents=True, exist_ok=True)
        (p2 / "meta.yaml").write_text(
            'title: "FlashAttention: Fast and Memory-Efficient Exact Attention"\nauthors: "Dao et al."\nvenue: "NeurIPS"\n'
            'year: 2022\ndoi: "10.48550/arxiv.2205.14135"\npages: 1\npdf_file: "A02.pdf"\n'
            'pdf_sha256: "0000"\npdf_location: "algorithms/pdf/A02.pdf"\n',
            encoding="utf-8",
        )
        (p2 / "A02_Dao_NeurIPS2022_FlashAttention.md").write_text(
            "=== p.1 ===\n\nFlashAttention achieves 3x speedup over standard attention [1] on GPT-2.\n\n"
            "# References\n[1] A. Vaswani et al., \"Attention Is All You Need,\" NeurIPS, 2017.\n",
            encoding="utf-8",
        )

        (self.tmp / "papers/triage/ingest_b1.tsv").write_text(
            "id\tfolder\tbatch\tdoi\tfirst_author\tyear\tvenue\ttitle\n"
            "A01\tpapers/architecture/ai_readable/A01_Vaswani_NeurIPS2017_Attention\tB1#01\t10.48550/arxiv.1706.03762\tVaswani\t2017\tNeurIPS\tAttention Is All You Need\n"
            "A02\tpapers/algorithms/ai_readable/A02_Dao_NeurIPS2022_FlashAttention\tB1#02\t10.48550/arxiv.2205.14135\tDao\t2022\tNeurIPS\tFlashAttention: Fast and Memory-Efficient Exact Attention\n",
            encoding="utf-8",
        )
        (self.tmp / "papers/triage/cards_b1.yaml").write_text(
            "- id: A01\n"
            "  relations: none[baseline paper]\n"
            "  cat: Architecture\n"
            "  title_short: Attention Is All You Need\n"
            "  tier: core\n"
            "  blocks: architecture;algorithm\n"
            "  process_v: WMT14\n"
            "  reason: Baseline transformer\n"
            "  symptoms: scalability;latency-overhead\n"
            "  problems: SYS-P01\n"
            "  core_a: 3\n"
            "  core_a_reason: Core baseline\n"
            "  highlight: Pure self-attention\n"
            "  use: |\n    Baseline complexity O(n^2).\n"
            "  infer: |\n    Needs optimization for >4K tokens.\n"
            "  kn:\n"
            '    - v: "28.4 BLEU @ WMT14 [Table 2]"\n'
            '      src: "Table 2"\n'
            '      q: "Our big model achieves 28.4 BLEU on the WMT 2014 English-to-German translation task."\n'
            "- id: A02\n"
            "  relations: improves:A01[§1,ref1]\n"
            "  cat: Algorithm\n"
            "  title_short: FlashAttention IO-Aware\n"
            "  tier: core\n"
            "  blocks: algorithm\n"
            "  process_v: A100 GPU\n"
            "  reason: IO-aware exact attention speedup\n"
            "  symptoms: memory-footprint;latency-overhead\n"
            "  problems: SYS-P01\n"
            "  core_a: 3\n"
            "  core_a_reason: Cuts HBM reads\n"
            "  highlight: 3x faster exact attention\n"
            "  use: |\n    Solves IO bottleneck.\n"
            "  infer: |\n    Directly applicable to long-context inference.\n"
            "  kn:\n"
            '    - v: "3 x @ GPT-2 [§1]"\n'
            '      src: "§1"\n'
            '      q: "FlashAttention achieves 3x speedup over standard attention [1] on GPT-2."\n',
            encoding="utf-8",
        )

    def test_end_to_end_pipeline(self):
        self._seed_two_papers()
        self.run_cmd(
            "papers/tools/cards_from_yaml.py",
            "papers/triage/cards_b1.yaml",
            "--ingest", "papers/triage/ingest_b1.tsv",
            "--source", "wanted_batch1",
        )
        self.run_cmd("papers/tools/check_core_tags.py", "papers/triage/core_tags.tsv")
        self.run_cmd("papers/tools/check_relations.py")
        self.run_cmd("papers/tools/cite_audit.py", "--offline")
        self.run_cmd("papers/tools/evo_graph.py", "check")
        self.run_cmd("papers/tools/evo_graph.py", "build")
        self.assertTrue((self.tmp / "papers/triage/evo_graph.html").exists())

        res = self.run_cmd("papers/tools/find_paper.py", "search", "SYS-P01", "--json")
        data = json.loads(res.stdout)
        self.assertEqual(data["total"], 2)

        ft = self.run_cmd("papers/tools/find_paper.py", "search", "GPT-2", "--fulltext", "--json")
        self.assertEqual(json.loads(ft.stdout)[0]["id"], "A02")

        nb = self.run_cmd("papers/tools/find_paper.py", "neighbors", "A02", "--json")
        self.assertEqual(json.loads(nb.stdout)[0]["id"], "A01")

        import uuid
        sid = f"unit_{uuid.uuid4().hex[:8]}"
        hook_in = json.dumps({
            "tool_name": "Edit",
            "tool_input": {
                "file_path": "docs/research_problems.md",
                "new_string": "### SYS-P01 scalability memory-footprint",
            },
            "session_id": sid,
        })
        hook_out = self.run_cmd(
            ".claude/hooks/paper_hint.py",
            stdin_text=hook_in,
            env_extra={"CLAUDE_PROJECT_DIR": str(self.tmp)},
        )
        self.assertIn("paper_hint", hook_out.stdout)

    def test_anti_hallucination_rejects_fake_quote(self):
        self._seed_two_papers()
        bad_yaml = self.tmp / "papers/triage/bad_cards.yaml"
        bad_yaml.write_text(
            "- id: A01\n"
            "  relations: none[test]\n"
            "  cat: Arch\n"
            "  title_short: Attention Is All You Need\n"
            "  tier: core\n"
            "  blocks: architecture\n"
            "  process_v: WMT14\n"
            "  reason: Test\n"
            "  symptoms: scalability\n"
            "  problems: SYS-P01\n"
            "  core_a: 3\n"
            "  core_a_reason: Test\n"
            "  highlight: Test\n"
            "  use: Test\n"
            "  infer: Test\n"
            "  kn:\n"
            '    - v: "99.9 BLEU @ WMT14 [Table 2]"\n'
            '      src: "Table 2"\n'
            '      q: "This sentence does not exist in the paper."\n',
            encoding="utf-8",
        )
        res = self.run_cmd(
            "papers/tools/cards_from_yaml.py",
            str(bad_yaml),
            "--ingest", "papers/triage/ingest_b1.tsv",
            check=False,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("引句找不到", res.stdout)

    def test_plk_cli_init_and_commands(self):
        from paper_library_kit.cli import main as plk_main
        target = self.tmp / "cli_proj"
        self.assertEqual(plk_main(["init", str(target)]), 0)
        self.assertTrue((target / "config/paper_config.yaml").is_file())
        self.assertTrue((target / "papers/triage/core_tags.tsv").is_file())
        self.assertTrue((target / "prompts/en/00_AGENT_LITERATURE_RULES.md").is_file())

        old_cwd = os.getcwd()
        try:
            os.chdir(target)
            self.assertEqual(plk_main(["check", "papers/triage/core_tags.tsv"]), 0)
            self.assertEqual(plk_main(["vocab"]), 0)
        finally:
            os.chdir(old_cwd)


if __name__ == "__main__":
    unittest.main()
