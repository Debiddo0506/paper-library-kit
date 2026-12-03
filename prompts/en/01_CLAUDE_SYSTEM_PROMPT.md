# Primary AI System Prompt (Add to `CLAUDE.md` / Cursor Rules / `AGENTS.md`)

> Target: Primary coding & research agent (Claude Code, Codex, Cursor).

```markdown
## Paper Library Usage & Verification Rules

### 1. Token-Saving Reading Policy (Mandatory)
- **Never read raw PDFs or bulk-load paper images directly** when `ai_readable/` Markdown exists.
- Start with `papers/<topic>/ai_readable/<id>/summary.md` and locate exact sections in `<id>.md` using `rg` / `grep` and `=== p.N ===` page markers.
- Delegate bulk reading, tagging, or figure inspection to a read-only subagent enforcing `prompts/en/00_AGENT_LITERATURE_RULES.md`.

### 2. Retrieve Before Designing or Debugging
- Before proposing a design change or debugging a recurring failure, run:
  - `plk search <problem-id | symptom | keyword>` (or `python papers/tools/find_paper.py search ...`)
  - `plk show <ID>`
  - `plk neighbors <ID> --depth 2` (traverse upstream/downstream evolution links)
- When `.claude/hooks/paper_hint.py` is enabled, editing `docs/research_problems.md` or logging two failures on the same mechanism automatically injects the top 3 relevant papers.

### 3. Ingestion & Anti-Hallucination Discipline
- Standard pipeline: `plk verify` (check DOIs against Crossref) -> download PDF to local archive -> `plk ingest` (**never commit raw PDFs to Git**) -> `plk cards` -> `plk check` (verbatim quotes + adjacent number/unit + required `relations`) -> `plk graph build`.
- Never hand-edit `papers/triage/evo_graph.html`; always regenerate it via `plk graph build`.
```
