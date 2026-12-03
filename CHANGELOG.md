# Changelog

All notable changes to this project are documented here. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows [SemVer](https://semver.org/).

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

[0.1.3]: https://github.com/Debiddo0506/paper-library-kit/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/Debiddo0506/paper-library-kit/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/Debiddo0506/paper-library-kit/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/Debiddo0506/paper-library-kit/releases/tag/v0.1.0
