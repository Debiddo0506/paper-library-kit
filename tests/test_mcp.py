"""Exercise the optional MCP server over a real stdio connection."""

import asyncio
import csv
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


KIT_ROOT = Path(__file__).resolve().parents[1]


def write_tsv(path, headers, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t")
        writer.writerow(headers)
        writer.writerows(rows)


class MCPTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix="plk_mcp_")
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        self.project = self.scratch / "rendering library"
        (self.project / "config").mkdir(parents=True)
        (self.project / "config/paper_config.yaml").write_text(
            "vocab: [tile-rendering]\n", encoding="utf-8"
        )
        shutil.copytree(KIT_ROOT / "papers/tools", self.project / "papers/tools")
        triage = self.project / "papers/triage"
        triage.mkdir()
        write_tsv(
            triage / "triage.tsv", ("id", "year", "title_short", "tier", "blocks", "path", "reason"),
            [
                ("R01", "2024", "Tile Rendering", "core", "algorithm", "papers/tile", ""),
                ("R02", "2025", "Tile Occlusion", "core", "algorithm", "papers/occlusion", ""),
                ("R03", "2025", "Vector Font Alignment", "core", "survey", "papers/fonts", ""),
            ],
        )
        write_tsv(
            triage / "core_tags.tsv", ("id", "symptoms", "problems", "relations", "core_a"),
            [
                ("R01", "tile-rendering", "CG-P01", "", "2"),
                ("R02", "tile-rendering", "CG-P01", "builds_on:R01[§2]", "2"),
                ("R03", "", "CG-P02", "", "1"),
            ],
        )
        write_tsv(triage / "cite_audit.tsv", ("s", "t", "class", "ev"), [("R02", "R03", "ok", "§3")])
        (self.project / "papers/occlusion").mkdir()
        (self.project / "papers/occlusion/body.md").write_text(
            "=== p.2 ===\n瓦片渲染 avoids overdraw.\n", encoding="utf-8"
        )
        self.env = {**os.environ, "PYTHONPATH": str(KIT_ROOT), "PYTHONUTF8": "1"}

    def run_cli(self, *args, no_site=False, cwd=None):
        python_flags = ["-S"] if no_site else []
        return subprocess.run(
            [sys.executable, *python_flags, "-m", "paper_library_kit.cli", *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=self.project if cwd is None else cwd,
            env=self.env,
        )

    def test_help_and_missing_extra(self):
        help_result = self.run_cli("mcp", "--help", no_site=True)
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("--project-dir", help_result.stdout)
        start = self.run_cli("mcp", no_site=True)
        self.assertNotEqual(start.returncode, 0)
        self.assertEqual(start.stdout, "")
        self.assertIn("paper-library-kit[mcp]", start.stderr)

        bad_dir = self.run_cli("mcp", "--project-dir", str(self.scratch), cwd=self.scratch)
        self.assertNotEqual(bad_dir.returncode, 0)
        self.assertEqual(bad_dir.stdout, "")
        self.assertIn("plk init", bad_dir.stderr)

    @unittest.skipUnless(importlib.util.find_spec("mcp"), "Install the mcp extra")
    async def test_stdio_queries_match_cli_json(self):
        from mcp import ClientSession
        from mcp.client.stdio import StdioServerParameters, stdio_client

        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "paper_library_kit.cli", "mcp", "--project-dir", str(self.project)],
            cwd=self.scratch,
            env=self.env,
        )
        cases = (
            ("search", {"terms": ["tile-rendering"], "limit": 1}, ["-n", "1", "tile-rendering"]),
            ("search", {"text": "CG-P01 R01", "block": "algorithm"}, ["--text", "CG-P01 R01", "--block", "algorithm"]),
            ("search", {"terms": ["瓦片渲染"], "fulltext": True}, ["--fulltext", "瓦片渲染"]),
            ("search", {"terms": ["--help"]}, ["--", "--help"]),
            ("show", {"paper_id": "r02"}, ["r02"]),
            ("neighbors", {"paper_id": "R01", "depth": 2, "include_cites": False}, ["R01", "--depth", "2", "--no-cites"]),
            ("path", {"start_id": "R01", "end_id": "R02"}, ["R01", "R02"]),
            ("path", {"start_id": "R01", "end_id": "R03"}, ["R01", "R03"]),
            ("path", {"start_id": "R01", "end_id": "R03", "include_cites": False},
             ["R01", "R03", "--no-cites"]),
        )
        async with (
            stdio_client(params) as (reader, writer),
            ClientSession(reader, writer, read_timeout_seconds=10) as client,
        ):
            await client.initialize()
            tools = (await client.list_tools()).tools
            self.assertEqual({tool.name for tool in tools}, {"search", "show", "neighbors", "path"})
            self.assertTrue(all(tool.annotations.read_only_hint for tool in tools))
            for name, arguments, cli_args in cases:
                with self.subTest(name=name, arguments=arguments):
                    cli = await asyncio.to_thread(self.run_cli, name, "--json", *cli_args)
                    self.assertEqual(cli.returncode, 0, cli.stderr)
                    expected = {"result": json.loads(cli.stdout)}
                    actual = await client.call_tool(name, arguments)
                    self.assertFalse(actual.is_error, actual.content)
                    self.assertEqual(actual.structured_content, expected)

            missing = await client.call_tool("show", {"paper_id": "missing"})
            self.assertTrue(missing.is_error)
            self.assertIn("missing", missing.content[0].text)
            valid = await client.call_tool("show", {"paper_id": "R01"})
            self.assertFalse(valid.is_error, valid.content)
