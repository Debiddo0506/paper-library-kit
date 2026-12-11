# Changelog

All notable changes to this project are documented here. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows [SemVer](https://semver.org/).

## [Unreleased]
### Fixed
- `plk neighbors` and `plk path` (text output) no longer crash with `TypeError: label() takes 2 positional arguments but 3 were given`; JSON / MCP output was unaffected.
- Demo cards no longer print the source twice (`[Abstract] [Abstract]`).
- Demo size is now described consistently as 16 papers across the CLI help, MCP server, README, `server.json` and `llms-install.md`.

### Changed
- README MCP examples use IDs that exist in the bundled demo (`M01`, `T01`, `SYS-P02`); `CONTRIBUTING.md` and `ROADMAP.md` point at the open issues (#1, #4, #6).

## [0.3.0] - 2026-12-03
### Added
- **Bilingual Interactive Evolution Graph (`evo_graph_template.html`)**: Automatic language detection (`?lang=en|zh`, `localStorage`, browser `navigator.language`) plus a top-right `[EN | 繁中]` toggle button translating lanes, filters, relation labels, stats, and evolution chains live (closes [#12](https://github.com/Debiddo0506/paper-library-kit/issues/12)).
- **Obsidian Vault Exporter (`plk export-obsidian`)**: Exports `Papers/<ID>.md` cards with YAML frontmatter, `[[wikilinks]]` for `builds_on` / `improves` / `tradeoff` / citation edges, `Problems/<PROB>.md` hub notes, and `00_Library_Index.md` MOC (closes [#9](https://github.com/Debiddo0506/paper-library-kit/issues/9)).
- **Cursor / Windsurf / Codex Rule Adapters (`plk agents`, `plk init --agents`)**: Ready-to-use templates in `prompts/adapters/` (`.cursorrules`, `.cursor/rules/paper-library.mdc`, `.windsurfrules`, `.windsurf/rules/paper-library.md`, `AGENTS.md`) mirroring `00_AGENT_LITERATURE_RULES.md` and `paper_hint.py` (closes [#10](https://github.com/Debiddo0506/paper-library-kit/issues/10)).
- **Zero-Dependency Okapi BM25 Fulltext Ranking**: `plk search --fulltext` ranks matches by pure-Python Okapi BM25 (`k1=1.5, b=0.75`) with cross-corpus IDF and length normalization across English & CJK tokens (closes [#5](https://github.com/Debiddo0506/paper-library-kit/issues/5)).
- **Auto-Quote Locator (`plk quote-find <ID> "phrase"`)**: Returns exact line numbers, nearest `=== p.N ===` page marker, and normalized verbatim `«...»` quotes (<= 25 words) ready for `core_tags.tsv` (closes [#7](https://github.com/Debiddo0506/paper-library-kit/issues/7)).
- **Domain Presets (`config/presets/`, `plk init --preset`)**: Built-in `ml_llm`, `analog_power`, and `bioinfo` domain presets with tuned topics, swimlane themes, controlled vocabulary, aliases, and starter problem definitions (closes [#13](https://github.com/Debiddo0506/paper-library-kit/issues/13), [#14](https://github.com/Debiddo0506/paper-library-kit/issues/14), [#15](https://github.com/Debiddo0506/paper-library-kit/issues/15)).

## [0.2.0] - 2026-12-03
### Added
- **Zero-setup demo (`plk demo` & `plk mcp --demo`)**: Bundles the 15-paper AI-Agent/RAG sample library so users can test CLI search/graph queries or launch an MCP stdio server immediately without preparing local PDFs (`uvx --from "paper-library-kit[mcp]" plk mcp --demo`).
- **English CLI output mode (`--lang en` / `PLK_LANG=en`)**: Added `--lang en|zh-TW` across `plk`, `check_core_tags.py`, `find_paper.py`, `gap_scan.py`, `lit_search.py`, `cards_from_yaml.py`, `import_bib.py`, and `paper_graph.py` (closes [#8](https://github.com/Debiddo0506/paper-library-kit/issues/8)).
- **BibTeX importer (`plk import-bib`)**: Pure-Python `.bib` parser with nested-brace cleanup, arXiv `eprint` -> DOI normalization, deduplication against existing `triage.tsv`, and `ingest_bib.tsv` + `meta.yaml` stub generation (closes [#2](https://github.com/Debiddo0506/paper-library-kit/issues/2)).
- **Direct arXiv fetcher (`plk ingest --arxiv`)**: Fetches arXiv Atom metadata + PDFs directly from IDs or URLs and defers `pymupdf` import so metadata helpers work cleanly in core-only installs (closes [#3](https://github.com/Debiddo0506/paper-library-kit/issues/3)).

## [0.1.3] - 2026-12-03
### Added
- Official MCP Registry metadata (`server.json` and `<!-- mcp-name: io.github.Debiddo0506/paper-library-kit -->` in `README.md`) plus automated GitHub OIDC `publish-mcp-registry` job in `.github/workflows/publish.yml`.
- Glama MCP directory metadata (`glama.json`) and score badge / online inspector documentation in `README.md`.

## [0.1.2] - 2026-12-03
### Added
- Optional stdio MCP server (`plk mcp`) and `paper-library-kit[mcp]` extra exposing `search`, `show`, `neighbors`, and `path` tools with CLI `--json` parity tests (by `@Boulea7` in [#16](https://github.com/Debiddo0506/paper-library-kit/pull/16), closes [#11](https://github.com/Debiddo0506/paper-library-kit/issues/11)).
- CI matrix now also syntax-checks `paper_library_kit/*.py` and runs the optional `.[mcp]` stdio integration tests across Linux, Windows, and macOS.

## [0.1.1] - 2026-12-03
### Fixed
- Verbatim quote check no longer gives false negatives on common PDF-extraction artifacts: ligatures (`ﬁ`, `ﬂ`, `ﬃ`), full-width characters, soft hyphens, zero-width characters, line-break hyphenation (`exam- ple`), curly quotes and dash variants. Matching remains exact (no fuzzy matching).

### Added
- CI matrix: Python 3.10–3.13 on Linux, Windows and macOS.
- Unit tests for quote normalization (`tests/test_norm.py`).
- PyPI publishing via Trusted Publishing; Dependabot; `SECURITY.md`, `CODE_OF_CONDUCT.md`, this changelog.

## [0.1.0] - 2026-12-02
### Added
- Initial release: `plk` CLI, PDF ingest/OCR, card & tag validators, relation graph, interactive evolution graph, Claude Code hook, bilingual prompts, 16-paper demo.

[Unreleased]: https://github.com/Debiddo0506/paper-library-kit/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/Debiddo0506/paper-library-kit/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Debiddo0506/paper-library-kit/compare/v0.1.3...v0.2.0
[0.1.3]: https://github.com/Debiddo0506/paper-library-kit/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/Debiddo0506/paper-library-kit/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/Debiddo0506/paper-library-kit/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/Debiddo0506/paper-library-kit/releases/tag/v0.1.0
