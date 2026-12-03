# Stage 2–3: PDF Conversion & Backlog Triage

---

## 1. Local PDF-to-Markdown Conversion Pipeline

1. Place downloaded PDFs into `<pdf_archive_dir>/wanted_batchN/` (filenames do not matter; matched automatically by DOI & title).
2. Prepare `papers/triage/ingest_bN.tsv` (see `papers/triage/ingest_template.tsv`).
3. Dry-run and convert:
   ```bash
   plk ingest --map papers/triage/ingest_bN.tsv --src wanted_batch1 --dry-run
   plk ingest --map papers/triage/ingest_bN.tsv --src wanted_batch1
   plk audit-pdfs
   ```
4. For scanned PDFs lacking an embedded text layer, run Tesseract OCR:
   ```bash
   plk ocr <pdf_path> <ai_readable_md_path>
   ```
5. Validate metadata and fill missing DOIs via OpenAlex:
   ```bash
   plk meta-health --apply
   ```

---

## 2. Backlog Triage Prompt (Generate `triage.tsv`)

```markdown
Following `papers/triage/TRIAGE_SPEC.md` and `config/paper_config.yaml`, classify every paper under `papers/*/ai_readable/`.

[Token-Saving Method]
- Read only `summary.md` (if present) plus the Abstract, end of Introduction, and Conclusion of the main `.md` file; record exact line numbers in `evidence`.
- Tiers:
  - `core`: Directly usable for our architecture, algorithm, experiments, or debugging.
  - `background`: Not directly implemented, but cited in Introduction / Related Work.
  - `noise`: Irrelevant to both design and writing, or an exact duplicate (`dup_of`).
- **When unsure, mark `background` and put `?` in `note` — never delete hastily.**

[Deliverables]
1. Complete TSV block (`id\tpath\tyear\ttitle_short\ttier\tblocks\tprocess_v\treason\tevidence\tdup_of\tnote`).
2. Summary count table (topic x tier).
3. Separate `noise` candidate table with 1-sentence reasons for human confirmation before running `plk triage-apply`.
4. Suspected duplicate pairs (e.g., conference vs. journal versions).
```
