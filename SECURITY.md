# Security Policy

## Supported versions
Only the latest release on PyPI receives fixes.

## Reporting a vulnerability
Please **do not** open a public issue. Use GitHub's private reporting:
https://github.com/Debiddo0506/paper-library-kit/security/advisories/new

You can expect an initial response within 7 days.

## Scope notes
- `plk` processes local PDFs and calls public metadata APIs (OpenAlex, Crossref). It never uploads your PDFs.
- The Claude Code hook (`.claude/hooks/paper_hint.py`) only reads your local library and writes a small cache under the system temp directory.
