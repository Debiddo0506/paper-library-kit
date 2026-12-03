# Roadmap & Good First Issues

Contributions are very welcome! Below are concrete, self-contained tasks suited for first-time contributors and maintainers.

## Parsers & Importers
- [ ] **Optional Marker / Docling backend for `ingest_pdf.py`** (`--parser pymupdf|marker|docling`) for equation-heavy PDFs.
- [x] **BibTeX importer** (`plk import-bib`) -> auto-generate `ingest_bib.tsv` and pre-populated `meta.yaml` ([#2](https://github.com/Debiddo0506/paper-library-kit/issues/2)). *(RIS / Zotero CSV extensions welcome!)*
- [x] **arXiv URL / ID direct downloader** (`plk ingest --arxiv 2310.06770`) fetching PDF + metadata in one command ([#3](https://github.com/Debiddo0506/paper-library-kit/issues/3)).
- [ ] **Improved multi-column / multi-panel figure bounding-box detector** in `ingest_pdf.py`.

## Verification & Search
- [x] **BM25 ranking fallback in `find_paper.py --fulltext`** (zero-dependency pure Python BM25 scoring; [#5](https://github.com/Debiddo0506/paper-library-kit/issues/5)).
- [ ] **Optional local embedding / hybrid rerank plugin** (`--semantic`, optional dependency) while keeping exact TSV/quote checks.
- [ ] **Auto-quote locator helper** (`plk quote-find <ID> "partial phrase"`) returning exact line numbers, page marker, and clean `«...»` string.
- [x] **English CLI output mode (`--lang en` / `PLK_LANG=en`)** across `check_core_tags.py`, `find_paper.py`, `gap_scan.py`, `lit_search.py`, and `cards_from_yaml.py` ([#8](https://github.com/Debiddo0506/paper-library-kit/issues/8)).

## Exporters & Agent Integrations
- [x] **Obsidian Vault exporter** (`summary.md` + `[[wikilinks]]` for `builds_on`/`improves`/`tradeoff`; `plk export-obsidian`; [#9](https://github.com/Debiddo0506/paper-library-kit/issues/9)).
- [x] **Cursor `.cursorrules` / Windsurf / Codex `AGENTS.md` hook & rule adapters** (`plk agents`, `prompts/adapters/`; [#10](https://github.com/Debiddo0506/paper-library-kit/issues/10)).
- [x] **MCP (Model Context Protocol) server wrapper** exposing `find_paper` (`search`, `show`, `neighbors`, `path`) as MCP tools ([#16](https://github.com/Debiddo0506/paper-library-kit/pull/16)).
- [x] **Static English UI toggle in `evo_graph_template.html`** (auto-detect + EN / 繁中 switch in the top bar; [#12](https://github.com/Debiddo0506/paper-library-kit/issues/12)).

## Domain Presets (`config/presets/`)
- [ ] **ML / LLM Systems preset** (`paper_config.yaml` + `research_problems.md`)
- [ ] **Analog / Power Electronics IC Design preset**
- [ ] **Bioinformatics / Computational Biology preset**
