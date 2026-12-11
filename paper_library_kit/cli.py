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
    "export-obsidian": ("papers/tools/export_obsidian.py", []),
    "quote-find": ("papers/tools/quote_find.py", []),
    "import-bib": ("papers/tools/import_bib.py", []),
    "search": ("papers/tools/find_paper.py", ["search"]),
    "show": ("papers/tools/find_paper.py", ["show"]),
    "vocab": ("papers/tools/find_paper.py", ["vocab"]),
    "neighbors": ("papers/tools/find_paper.py", ["neighbors"]),
    "path": ("papers/tools/find_paper.py", ["path"]),
}

HELP_TEXT = f"""paper-library-kit (plk) v{__version__}
Git-native, anti-hallucination literature knowledge graph & AI-readable library CLI.

Usage:
  plk [--lang en|zh-TW] <command> ...
  plk init [TARGET_DIR] [--preset NAME] [--agents TARGETS]  Scaffold a project (presets: ml_llm, analog_power, bioinfo)
  plk agents [all|cursor|windsurf|codex]                    Install Cursor, Windsurf, or Codex AGENTS.md rules
  plk demo [--dir DIR] [--mcp]                              Launch a 16-paper real AI-Agent/RAG demo (no PDFs needed)
  plk search <terms...>         Search papers by problem ID, controlled vocab, alias, or --fulltext (BM25)
  plk show <ID>                 Show full card, numbers, and evolution links for one paper
  plk quote-find <ID> "phrase"  Locate verbatim «...» quote, page marker, and line numbers for core_tags.tsv
  plk neighbors <ID>            Traverse citation & semantic relation graph (--depth N)
  plk path <ID_A> <ID_B>        Find shortest evolution path between two papers
  plk vocab                     List controlled vocabulary usage counts
  plk mcp [--project-dir DIR | --demo]  Serve local paper queries over MCP stdio (optional)
  plk verify <file.md>          Verify all DOIs in a markdown file against Crossref (catch fake DOIs)
  plk lit <search|refs|cites>   Query Crossref / OpenAlex academic APIs with local deduplication
  plk import-bib <refs.bib>     Import BibTeX references into ingest TSV & meta.yaml stubs
  plk ingest [options]          Convert PDFs (--map TSV) or fetch arXiv papers (--arxiv ID_OR_URL)
  plk ocr <pdf> <md>            Add Tesseract OCR text layer to scanned PDF pages
  plk audit-pdfs [options]      Run 6-point AI-readable completeness audit
  plk cards <yaml> [options]    Build summary.md & TSV rows with verbatim quote verification
  plk check [tsv]               Validate vocab, problem IDs, relations, and adjacent number+unit quotes
  plk meta-health [--apply]     Audit meta.yaml against OpenAlex and fill missing DOIs
  plk backfill <rel|tag|merge>  Batch missing relation/tag tasks for AI subagents
  plk cites [--offline|--merge] 4-source citation cross-audit (manual x text x OpenAlex x author-year)
  plk graph <check|build>       Validate relation graph and compile interactive evo_graph.html
  plk export-obsidian [options] Export paper cards, problem hubs, and [[wikilinks]] to an Obsidian vault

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


def _default_demo_dir() -> Path:
    return Path.home() / ".cache" / "paper-library-kit" / "demo"


def ensure_demo_project(target_dir: Path | None = None, force: bool = False, build_html: bool = True) -> Path:
    import importlib.util

    target = (target_dir or _default_demo_dir()).resolve()
    sentinel = target / "papers" / "triage" / "core_tags.tsv"
    if not force and sentinel.is_file() and (target / "papers" / "tools" / "find_paper.py").is_file():
        return target
    if force and target.exists():
        shutil.rmtree(target)

    bundle = _bundle_root()
    demo_script = bundle / "examples" / "demo_build.py"
    if not demo_script.is_file():
        demo_script = Path(__file__).resolve().parent.parent / "examples" / "demo_build.py"
    spec = importlib.util.spec_from_file_location("plk_demo_build", demo_script)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load demo builder: {demo_script}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build_demo_project(target, source_root=bundle, build_html=build_html)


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


ADAPTER_FILES = {
    "cursor": [
        ("prompts/adapters/.cursorrules", ".cursorrules"),
        ("prompts/adapters/cursor_paper_library.mdc", ".cursor/rules/paper-library.mdc"),
    ],
    "windsurf": [
        ("prompts/adapters/.windsurfrules", ".windsurfrules"),
        ("prompts/adapters/windsurf_paper_library.md", ".windsurf/rules/paper-library.md"),
    ],
    "codex": [
        ("prompts/adapters/AGENTS.md", "AGENTS.md"),
    ],
}


def _install_agent_adapters(target: Path, targets: list[str], force: bool = False) -> int:
    src_root = _bundle_root()
    selected: list[str] = []
    for raw in targets:
        for tok in raw.split(","):
            name = tok.strip().lower()
            if name in ("all", "*"):
                for k in ("cursor", "windsurf", "codex"):
                    if k not in selected:
                        selected.append(k)
            elif name == "agents":
                if "codex" not in selected:
                    selected.append("codex")
            elif name in ADAPTER_FILES:
                if name not in selected:
                    selected.append(name)
            elif name:
                raise ValueError(f"Unknown agent adapter '{name}' (choose from: all, cursor, windsurf, codex).")

    installed = 0
    for key in selected:
        for rel_src, rel_dst in ADAPTER_FILES[key]:
            s = src_root / rel_src
            d = target / rel_dst
            if not s.is_file():
                continue
            if force or not d.exists():
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(s, d)
                print(f"  + {rel_dst}")
                installed += 1
    return installed


def cmd_agents(args: list[str]) -> int:
    import argparse

    ap = argparse.ArgumentParser(
        prog="plk agents",
        description="Install AI coding agent rule adapters (.cursorrules, Windsurf rules, Codex AGENTS.md).",
    )
    ap.add_argument(
        "targets",
        nargs="*",
        default=["all"],
        help="Adapters to install: all (default), cursor, windsurf, codex",
    )
    ap.add_argument("--dir", type=Path, default=None, help="Target project directory (default: current directory)")
    ap.add_argument("--force", action="store_true", help="Overwrite existing rule files")
    parsed = ap.parse_args(args)

    target = (parsed.dir or Path.cwd()).resolve()
    target.mkdir(parents=True, exist_ok=True)
    try:
        n = _install_agent_adapters(target, parsed.targets, force=parsed.force)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    print(f"Installed {n} agent rule adapter file(s) in {target}")
    return 0


def cmd_init(args: list[str]) -> int:
    import argparse

    src = _bundle_root()
    presets_root = src / "config" / "presets"
    avail_presets = sorted(p.name for p in presets_root.iterdir() if p.is_dir()) if presets_root.is_dir() else []

    ap = argparse.ArgumentParser(prog="plk init", description="Scaffold paper-library-kit into a project directory.")
    ap.add_argument("target_dir", nargs="?", default=".", help="Target directory (default: current directory)")
    ap.add_argument("--agents", default="", help="Also install rule adapters (e.g. all, cursor,windsurf,codex)")
    ap.add_argument("--preset", default="", help=f"Apply domain preset config ({', '.join(avail_presets) or 'none'})")
    ap.add_argument("--list-presets", action="store_true", help="List available domain presets and exit")
    parsed = ap.parse_args(args)

    if parsed.list_presets:
        print("Available presets:", ", ".join(avail_presets) if avail_presets else "(none)")
        return 0

    preset_dir: Path | None = None
    if parsed.preset:
        preset_dir = presets_root / parsed.preset
        if not preset_dir.is_dir():
            print(
                f"Error: Unknown preset '{parsed.preset}'. Available: {', '.join(avail_presets)}",
                file=sys.stderr,
            )
            return 2

    target = Path(parsed.target_dir).resolve()
    target.mkdir(parents=True, exist_ok=True)
    items = ["config", "docs", "papers", "prompts", ".claude", "init_library.py", ".gitignore"]
    total = 0
    for name in items:
        s = src / name
        if s.exists():
            total += _copy_if_missing(s, target / name)
    if preset_dir is not None:
        cfg_src = preset_dir / "paper_config.yaml"
        prob_src = preset_dir / "research_problems.md"
        if cfg_src.is_file():
            shutil.copy2(cfg_src, target / "config" / "paper_config.yaml")
        if prob_src.is_file():
            shutil.copy2(prob_src, target / "docs" / "research_problems.md")
        print(f"Applied domain preset '{parsed.preset}'")
    if parsed.agents:
        try:
            total += _install_agent_adapters(target, [parsed.agents], force=False)
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
    print(f"Scaffolded {total} new file(s) into {target}")
    res = subprocess.run([sys.executable, str(target / "init_library.py")], cwd=target)
    return res.returncode


def cmd_demo(args: list[str], env: dict[str, str]) -> int:
    import argparse

    ap = argparse.ArgumentParser(prog="plk demo", description="Build and explore the 16-paper AI-Agent/RAG demo library.")
    ap.add_argument("--dir", type=Path, default=None, help="Directory to write demo library (default: ~/.cache/paper-library-kit/demo)")
    ap.add_argument("--force", action="store_true", help="Rebuild the demo directory even if it already exists")
    ap.add_argument("--no-graph", action="store_true", help="Skip compiling interactive HTML graph (faster)")
    ap.add_argument("--mcp", action="store_true", help="Start MCP stdio server on the demo library immediately")
    parsed = ap.parse_args(args)

    demo_dir = ensure_demo_project(parsed.dir, force=parsed.force, build_html=not parsed.no_graph)
    if parsed.mcp:
        from .mcp_server import main as serve_mcp

        return serve_mcp(["--project-dir", str(demo_dir)])

    en = env.get("PLK_LANG", "").lower() == "en" or "--lang" in args
    print(f"Demo library ready at: {demo_dir}")
    html_path = demo_dir / "papers" / "triage" / "evo_graph.html"
    if html_path.is_file():
        print(f"Interactive evolution graph: {html_path}")
    print("\n--- Sample query: plk search SYS-P02 ---")
    sys.stdout.flush()
    find_script = demo_dir / "papers" / "tools" / "find_paper.py"
    run_env = {**env, "PLK_LANG": env.get("PLK_LANG") or "en"}
    subprocess.run([sys.executable, str(find_script), "search", "SYS-P02", "-n", "3"], cwd=demo_dir, env=run_env)
    print(f"\nTry more commands inside `{demo_dir}` (or pass `--mcp` to serve over MCP stdio):")
    print(f"  cd \"{demo_dir}\" && plk --lang en show M03")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    env = os.environ.copy()
    while args and (args[0] == "--lang" or args[0].startswith("--lang=")):
        if args[0].startswith("--lang="):
            env["PLK_LANG"] = args[0].split("=", 1)[1]
            args = args[1:]
        elif len(args) >= 2:
            env["PLK_LANG"] = args[1]
            args = args[2:]
        else:
            print("Missing value for --lang (expected en or zh-TW).", file=sys.stderr)
            return 2

    if not args or args[0] in ("-h", "--help", "help"):
        print(HELP_TEXT)
        return 0
    if args[0] in ("-V", "--version"):
        print(f"paper-library-kit {__version__}")
        return 0
    cmd, rest = args[0], args[1:]
    if cmd == "init":
        return cmd_init(rest)
    if cmd == "agents":
        return cmd_agents(rest)
    if cmd == "demo":
        return cmd_demo(rest, env)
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
            "Run `plk init` in your project directory first (or try `plk demo`).",
            file=sys.stderr,
        )
        return 1
    script_rel, prefix = SUBCOMMANDS[cmd]
    script = root / script_rel
    res = subprocess.run([sys.executable, str(script), *prefix, *rest], cwd=root, env=env)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
