# Stage 3: YAML Card Creation & Verbatim Verification

> Never let an LLM scatter hand-edited `summary.md` files and TSV rows without verification. Have the LLM author `papers/triage/cards_bN.yaml`, then run `plk cards` + `plk check` — the scripts reject any missing quote, unknown vocabulary term, or disconnected number/unit.

---

## Prompt: Author `cards_bN.yaml`

```markdown
Create `papers/triage/cards_bN.yaml` for the newly converted batch in `papers/triage/ingest_bN.tsv` (following `papers/triage/cards_template.yaml`).

[Required Context]
- `config/paper_config.yaml` (allowed `vocab` and `themes`/`blocks`)
- `docs/research_problems.md` (valid problem IDs such as `SYS-P01`)
- `papers/triage/triage.tsv` (existing paper IDs for `relations`)

[Strict Validation Rules]
1. **symptoms**: Use ONLY terms defined in `config/paper_config.yaml` `vocab` (semicolon-separated). List suggested new terms separately at the end of your reply.
2. **problems**: Link matching IDs from `docs/research_problems.md`, or `-`.
3. **relations (mandatory, never `-` or blank)**:
   - Inspect each paper's body and References section to identify links to existing library papers.
   - Format: `builds_on:<id>[§/Fig/refN]`, `improves:<id>[source]`, `tradeoff:<id>[source]` (semicolon-separated).
   - If truly no related paper exists in the library yet, write `none[<explicit reason>]`.
4. **kn (key_numbers) verbatim grounding**:
   - `v`: `"<value> <unit> @ <condition>"` (value and unit must appear adjacent in the quoted text).
   - `src`: `"Fig.3"`, `"Table 2"`, `"§4.2"`, etc.
   - `q`: `"Exact verbatim substring copied from the AI-readable .md"` (no paraphrasing, no semicolons inside `q`).
5. **use / infer separation**: Keep `[Source]` evidence in `use` and label extrapolations clearly in `infer`.

[Verification Commands]
```bash
plk cards papers/triage/cards_bN.yaml --ingest papers/triage/ingest_bN.tsv --source wanted_batchN
plk check papers/triage/core_tags.tsv
```
Confirm `錯誤統計：無` (zero errors) before finishing.
```
