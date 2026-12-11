# Installing Paper Library Kit (`plk`) MCP Server

This guide helps coding agents (Claude Code, Cline, Cursor, Windsurf) install and configure the `paper-library-kit` MCP server in one step.

## Option 1: Zero-Clone Setup with `uvx` (Recommended)

### Try immediately with the built-in 16-paper AI-Agent/RAG demo library
```json
{
  "mcpServers": {
    "paper-library": {
      "command": "uvx",
      "args": [
        "--from",
        "paper-library-kit[mcp]",
        "plk",
        "mcp",
        "--demo"
      ]
    }
  }
}
```

### Connect to a local research library directory
First initialize a folder once if you do not have one yet:
```bash
uvx --from "paper-library-kit[mcp]" plk init /path/to/my-research
```
Then add the MCP server pointing to `/path/to/my-research`:
```json
{
  "mcpServers": {
    "paper-library": {
      "command": "uvx",
      "args": [
        "--from",
        "paper-library-kit[mcp]",
        "plk",
        "mcp",
        "--project-dir",
        "/path/to/my-research"
      ]
    }
  }
}
```

## Option 2: Install via `pip`

```bash
pip install "paper-library-kit[mcp]"
plk mcp --demo
# Or with your own initialized directory:
plk mcp --project-dir /path/to/my-research
```

## Exposed Tools (Read-Only)
- `search(terms, limit, block, text, fulltext)`: Query papers by controlled vocabulary, problem ID, alias, or full-text Markdown.
- `show(paper_id)`: Return full card metadata, quantitative claims, verbatim quotes, and relation links.
- `neighbors(paper_id, depth, include_cites)`: Multi-hop traversal of `improves` / `builds_on` / `tradeoff` / citation edges.
- `path(start_id, end_id, include_cites)`: Shortest technical lineage path between two papers.
