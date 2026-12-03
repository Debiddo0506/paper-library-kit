# Stage 4: Relation Graph, 4-Source Citation Audit & Evolution Web UI

---

## Step 1: Batch Backfill `relations`

Generate <= 25-paper backfill batches with citation clues and in-text context sentences:
```bash
plk cites --offline
plk backfill rel --size 25
plk rel-context --tsv papers/triage/backfill/rel_<topic>_01.tsv > /tmp/rel_ctx.txt
```

Prompt for helper AI:
```markdown
Fill the `proposed_relations` column in `papers/triage/backfill/rel_<topic>_01.tsv`.

[Rules]
1. Use only `builds_on:<ID>[source]`, `improves:<ID>[source]`, or `tradeoff:<ID>[source]` (semicolon-separated).
2. Only add `builds_on`/`improves` if the source paper explicitly cites or discusses the target in its full `.md` text (verify with `rel_context` output).
3. If no related paper exists in the library, write `none[<reason>]`.
4. Return the complete TSV block with `proposed_relations` and `note` filled.
```

Merge and verify:
```bash
plk backfill merge papers/triage/backfill/rel_<topic>_01.tsv
plk check-relations
plk check papers/triage/core_tags.tsv
```

---

## Step 2: 4-Source Citation Cross-Audit

```bash
plk cites
```
Have a helper AI verify the uncertain pairs in `papers/triage/cite_review.tsv`:
```markdown
For each row in `papers/triage/cite_review.tsv`, check whether paper A (`A_path` full `.md`, NOT `summary.md`) actually cites paper B (`B_title`, `B_year`, `B_author`) in its References/Bibliography section.

Output ONLY a TSV block with columns: `n\tanswer\tref_no\tnote`
- `answer`: strictly `是` (Yes), `否` (No), or `不確定` (Uncertain)
- `ref_no`: citation number (e.g. `24`), or `-`
- `note`: short reason (<= 30 chars)
```

Merge verified answers:
```bash
plk cites --merge resp_cite.md
```

---

## Step 3: Build & Explore the Interactive Evolution Graph

```bash
plk graph check
plk graph build   # Outputs papers/triage/evo_graph.html
plk neighbors <ID> --depth 2
plk path <ID_A> <ID_B>
```
