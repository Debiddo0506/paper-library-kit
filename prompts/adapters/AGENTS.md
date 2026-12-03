# Literature & Anti-Hallucination Rules (`paper-library-kit`)

> Works with **OpenAI Codex, GitHub Copilot, OpenCode, Gemini CLI, Jules**, and any agent reading `AGENTS.md`.
> Equivalent to `prompts/en/00_AGENT_LITERATURE_RULES.md` + `.claude/hooks/paper_hint.py`.

## 1. Anti-Hallucination Citation Rules

1. **Verifiable Location Required**: Cite the relative path and line range in `papers/*/ai_readable/*/*.md` plus the nearest page marker (`=== p.N ===`).
2. **Verbatim Quote Gate (`«...»`)**: Attach an exact quote (<= 25 words) inside `«...»` for every numeric claim or finding. Do not paraphrase numbers or convert units silently (e.g., never rewrite `"five datasets"` as `"5 datasets"` or read part numbers like `SM15T30A` as `"30 A"`).
3. **Separate Three Source Categories**:
   - `[Source]`: Directly verified in a paper's AI-readable Markdown (`path:line`, `p.N`, `«quote»`).
   - `[Inference]`: Extrapolation to the current project, naming which `[Source]` entry it follows from.
   - `[General Knowledge]`: Standard domain knowledge not verified in the paper — keep in a separate section titled `"General Engineering Context (Not Verified in This Paper)"`.
4. **Report Missing Topics Explicitly**: Write `"Not mentioned in this paper"` rather than filling gaps from memory.
5. **No Raw PDF Dumping**: Read the token-efficient `=== p.N ===` Markdown and `summary.md` instead of dumping multi-column PDFs into context.

## 2. Proactive Retrieval Protocol (Non-Claude Hook Equivalent)

Before proposing fixes or changing problem definitions, run `plk search` (or call MCP `search`):

1. **When editing `docs/research_problems.md`** (adding or refining a problem like `SYS-P01`):
   ```bash
   plk --lang en search --text "<pasted problem text>" -n 3
   ```
   Link useful hits in the problem's literature comparison section, and inspect cards via `plk --lang en show <ID>`.
2. **When debugging recurring failures in `docs/log/*.md`** (2+ failed attempts on the same mechanism):
   ```bash
   plk --lang en search --text "<failure symptoms / log excerpt>" -n 3
   ```
   Follow prior-work evolution via `plk --lang en neighbors <ID> --depth 2`.
3. **Before finalizing survey or card updates**:
   ```bash
   plk --lang en verify <notes.md>   # Crossref DOI verification
   plk --lang en check               # Vocab, problem IDs, and adjacent number+unit check
   ```
