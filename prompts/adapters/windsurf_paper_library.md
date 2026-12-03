---
trigger: always_on
---

# Windsurf Rules — paper-library-kit Literature Verification & Retrieval

1. **Verifiable Citations Only**: Cite `<path>:<line_range>`, `=== p.N ===`, and an exact verbatim `«quote»` (<= 25 words) from the paper's AI-readable Markdown for every metric or finding. Never alter units or numeric precision.
2. **Strict Source Separation**: Separate `[Source]`, `[Inference]`, and `[General Knowledge]`. Write `"Not mentioned in this paper"` if absent.
3. **Proactive Retrieval (Hook Equivalent)**:
   - Whenever updating `docs/research_problems.md` or recording a 2nd failure in `docs/log/*.md`, run `plk --lang en search --text "<excerpt>" -n 3` (or use the `search` MCP tool).
   - Inspect card details with `plk --lang en show <ID>` and relation chains with `plk --lang en neighbors <ID> --depth 2`.
4. **Validation Gates**: Run `plk --lang en verify <notes.md>` to check DOIs against Crossref and `plk --lang en check` to enforce verbatim quotes and number+unit adjacency.
