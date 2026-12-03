#!/usr/bin/env python3
"""Unified CLI (`plk`) for paper-library-kit."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import __version__

SUBCOMMANDS = {
    "lit": ("papers/tools/lit_search.py", []),
    "verify": ("papers/tools/lit_search.py", ["verify"]),
    "chain": ("papers/tools/cite_chain.py", []),
    "gap": ("papers/tools/gap_scan.py", []),
    "ingest": ("papers/tools/ingest_pdf.py", []),
    "ocr": ("papers/tools/ocr_pages.py", []),
    "audit-pdfs": ("papers/tools/check_ai_readable.py", []),
    "cards": ("papers/tools/cards_from_yaml.py", []),
    "check": ("papers/tools/check_core_tags.py", []),
    "meta-health": ("papers/tools/meta_health.py", []),
    "retag": ("papers/tools/retag_candidates.py", []),
    "triage-apply": ("papers/tools/triage_apply.py", []),
    "backfill": ("papers/tools/backfill_seed.py", []),
    "rel-context": ("papers/tools/rel_context.py", []),
    "check-relations": ("papers/tools/check_relations.py", []),
    "cites": ("papers/tools/cite_audit.py", []),
    "graph": ("papers/tools/evo_graph.py", []),
    "search": ("papers/tools/find_paper.py", ["search"]),
    "show": ("papers/tools/find_paper.py", ["show"]),
    "vocab": ("papers/tools/find_paper.py", ["vocab"]),
    "neighbors": ("papers/tools/find_paper.py", ["neighbors"]),
    "path": ("papers/tools/find_paper.py", ["path"]),
}

HELP_TEXT = f"""paper-library-kit (plk) v{__version__}
Git-native, anti-hallucination literature knowledge graph & AI-readable library CLI.

Usage:
  plk init [TARGET_DIR]        Scaffold paper-library-kit into a project and initialize folders
  plk search <terms...>        Search papers by problem ID, controlled vocab, alias, or --fulltext
  plk show <ID>                Show full card, numbers, and evolution links for one paper
  plk neighbors <ID>           Traverse citation & semantic relation graph (--depth N)
  plk path <ID_A> <ID_B>       Find shortest evolution path between two papers
  plk vocab                    List controlled vocabulary usage counts
  plk mcp [--project-dir DIR]  Serve local paper queries over MCP stdio (optional)
  plk verify <file.md>         Verify all DOIs in a markdown file against Crossref (catch fake DOIs)
  plk lit <search|refs|cites>  Query Crossref / OpenAlex academic APIs with local deduplication
  plk chain [options]          Expand backward/forward citation chains from seed papers
  plk gap [--all]              Scan research_problems.md for uncovered literature gaps
  plk ingest [options]         Convert PDFs to AI-readable Markdown + cropped figures + SHA-256 meta
  plk ocr <pdf> <md>           Add Tesseract OCR text layer to scanned PDF pages
  plk audit-pdfs [options]     Run 6-point AI-readable completeness audit
  plk cards <yaml> [options]   Build summary.md & TSV rows with verbatim quote verification
  plk check [tsv]              Validate vocab, problem IDs, relations, and adjacent number+unit quotes
  plk meta-health [--apply]    Audit meta.yaml against OpenAlex and fill missing DOIs
  plk backfill <rel|tag|merge> Batch missing relation/tag tasks for AI subagents
  plk cites [--offline|--merge] 4-source citation cross-audit (manual x text x OpenAlex x author-year)
  plk graph <check|build>      Validate relation graph and compile interactive evo_graph.html

Pass `--help` after any subcommand for detailed flags (e.g., `plk search --help`).
"""


def _bundle_root() -> Path:
    pkg_dir = Path(__file__).resolve().parent
    bundled = pkg_dir / "_bundle"
    if bundled.is_dir():
        return bundled
    repo_root = pkg_dir.parent
    if (repo_root / "papers" / "tools").is_dir():
        return repo_root
    raise RuntimeError("Cannot locate bundled starter templates.")


def _find_project_root(start: Path) -> Path | None:
    cur = start.resolve()
    for p in (cur, *cur.parents):
        if (p / "papers" / "tools").is_dir() and (p / "config" / "paper_config.yaml").is_file():
            return p
    return None


def _copy_if_missing(src: Path, dst: Path) -> int:
    copied = 0
    if src.is_file():
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
        return copied
    for root, dirs, files in os.walk(src):
        if "__pycache__" in root:
            continue
        rel = Path(root).relative_to(src)
        (dst / rel).mkdir(parents=True, exist_ok=True)
        for fn in files:
            s = Path(root) / fn
            t = dst / rel / fn
            if not t.exists():
                shutil.copy2(s, t)
                copied += 1
    return copied


def cmd_init(args: list[str]) -> int:
    target = Path(args[0]).resolve() if args else Path.cwd()
    target.mkdir(parents=True, exist_ok=True)
    src = _bundle_root()
    items = ["config", "docs", "papers", "prompts", ".claude", "init_library.py", ".gitignore"]
    total = 0
    for name in items:
        s = src / name
        if s.exists():
            total += _copy_if_missing(s, target / name)
    print(f"Scaffolded {total} new file(s) into {target}")
    res = subprocess.run([sys.executable, str(target / "init_library.py")], cwd=target)
    return res.returncode


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help", "help"):
        print(HELP_TEXT)
        return 0
    if args[0] in ("-V", "--version"):
        print(f"paper-library-kit {__version__}")
        return 0
    cmd, rest = args[0], args[1:]
    if cmd == "init":
        return cmd_init(rest)
    if cmd == "mcp":
        from .mcp_server import main as serve_mcp

        return serve_mcp(rest)
    if cmd not in SUBCOMMANDS:
        print(f"Unknown command: {cmd}\nRun `plk --help` to see available commands.", file=sys.stderr)
        return 2
    root = _find_project_root(Path.cwd())
    if root is None:
        print(
            "Error: Not inside an initialized paper-library-kit project (missing config/paper_config.yaml or papers/tools/).\n"
            "Run `plk init` in your project directory first.",
            file=sys.stderr,
        )
        return 1
    script_rel, prefix = SUBCOMMANDS[cmd]
    script = root / script_rel
    res = subprocess.run([sys.executable, str(script), *prefix, *rest], cwd=root)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
