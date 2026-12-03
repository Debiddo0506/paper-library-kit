# Roadmap & Good First Issues

Contributions are very welcome! Below are concrete, self-contained tasks suited for first-time contributors and maintainers.

## Parsers & Importers
- [ ] **Optional Marker / Docling backend for `ingest_pdf.py`** (`--parser pymupdf|marker|docling`) for equation-heavy PDFs.
- [ ] **BibTeX / RIS / Zotero CSV importer** -> auto-generate `ingest_bN.tsv` and pre-populated `meta.yaml`.
- [ ] **arXiv URL / ID direct downloader** (`plk ingest --arxiv 2310.06770`) fetching PDF + metadata in one command.
- [ ] **Improved multi-column / multi-panel figure bounding-box detector** in `ingest_pdf.py`.

## Verification & Search
- [ ] **BM25 ranking fallback in `find_paper.py --fulltext`** (zero-dependency pure Python BM25 scoring).
- [ ] **Optional local embedding / hybrid rerank plugin** (`--semantic`, optional dependency) while keeping exact TSV/quote checks.
- [ ] **Auto-quote locator helper** (`plk quote-find <ID> "partial phrase"`) returning exact line numbers, page marker, and clean `«...»` string.
- [ ] **English CLI output mode (`--lang en`)** across `check_core_tags.py`, `find_paper.py`, and `gap_scan.py`.

## Exporters & Agent Integrations
- [ ] **Obsidian Vault exporter** (`summary.md` + `[[wikilinks]]` for `builds_on`/`improves`/`tradeoff`).
- [ ] **Cursor `.cursorrules` / Windsurf / Codex `AGENTS.md` hook & rule adapters**.
- [x] **MCP (Model Context Protocol) server wrapper** exposing `find_paper` (`search`, `show`, `neighbors`, `path`) as MCP tools ([#16](https://github.com/Debiddo0506/paper-library-kit/pull/16)).
- [ ] **Static English UI toggle in `evo_graph_template.html`** (EN / 繁中 language switch in the top bar).

## Domain Presets (`config/presets/`)
- [ ] **ML / LLM Systems preset** (`paper_config.yaml` + `research_problems.md`)
- [ ] **Analog / Power Electronics IC Design preset**
- [ ] **Bioinformatics / Computational Biology preset**
