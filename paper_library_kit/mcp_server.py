"""Start the optional stdio MCP adapter for the local paper query commands."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

from .cli import _find_project_root, ensure_demo_project


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="plk mcp", description="Serve local paper queries over MCP stdio."
    )
    parser.add_argument(
        "--project-dir",
        type=Path,
        default=None,
        help="Find the initialized library from this directory (default: current directory).",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Serve the built-in 15-paper AI-Agent/RAG demo library (no setup required).",
    )
    args = parser.parse_args(argv)

    if args.demo:
        root = ensure_demo_project(args.project_dir)
    else:
        root = _find_project_root(args.project_dir or Path.cwd())
    if root is None or not (root / "papers/tools/find_paper.py").is_file():
        parser.exit(1, "No initialized paper library found. Run plk init first (or pass --demo).\n")

    try:
        from mcp.server import MCPServer
    except ImportError:
        parser.exit(1, "MCP support requires pip install 'paper-library-kit[mcp]'.\n")

    from mcp.server.mcpserver.exceptions import ToolError
    from mcp.types import ToolAnnotations

    server = MCPServer("paper-library-kit")
    annotations = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
    script = root / "papers/tools/find_paper.py"

    def query(command: str, *args: str) -> dict[str, Any]:
        result = subprocess.run(
            [sys.executable, str(script), command, "--json", *args],
            cwd=root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        if result.returncode:
            message = result.stderr.strip() or f"{command} exited with status {result.returncode}."
            raise ToolError(message)
        return {"result": json.loads(result.stdout)}

    @server.tool(annotations=annotations)
    def search(
        terms: list[str] | None = None,
        limit: int = 5,
        block: str | None = None,
        text: str | None = None,
        fulltext: bool = False,
    ) -> dict[str, Any]:
        """Search by terms, problem ID, block, or text. Full-text mode searches paper Markdown."""
        args = ["-n", str(limit)]
        if block is not None:
            args.append(f"--block={block}")
        if text is not None:
            args.append(f"--text={text}")
        if fulltext:
            args.append("--fulltext")
        return query("search", *args, "--", *(terms or []))

    @server.tool(annotations=annotations)
    def show(paper_id: str) -> dict[str, Any]:
        """Read the indexed card for a paper ID."""
        return query("show", "--", paper_id)

    @server.tool(annotations=annotations)
    def neighbors(
        paper_id: str, depth: int = 1, include_cites: bool = True,
    ) -> dict[str, Any]:
        """Traverse the paper graph from a paper ID up to the given depth."""
        args = ["--depth", str(depth)]
        if not include_cites:
            args.append("--no-cites")
        return query("neighbors", *args, "--", paper_id)

    @server.tool(annotations=annotations)
    def path(start_id: str, end_id: str, include_cites: bool = True) -> dict[str, Any]:
        """Find the shortest graph path between two paper IDs, or return null."""
        args = [] if include_cites else ["--no-cites"]
        return query("path", *args, "--", start_id, end_id)

    server.run(transport="stdio")
    return 0
