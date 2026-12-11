# Contributing to Paper Library Kit

Thank you for helping make AI-assisted literature research verifiable, low-token, and hallucination-free!

## Ways to Contribute

1. **Report bugs or edge cases** (PDF cropping quirks, Unicode normalization in quote verification, OpenAlex/Crossref rate-limit edge cases).
2. **Pick up a `good first issue` from [`ROADMAP.md`](ROADMAP.md)** — such as a Marker/Docling parser backend ([#1](https://github.com/Debiddo0506/paper-library-kit/issues/1)), a multi-column figure detector ([#4](https://github.com/Debiddo0506/paper-library-kit/issues/4)), a semantic reranker ([#6](https://github.com/Debiddo0506/paper-library-kit/issues/6)), RIS / Zotero CSV importers, or new domain presets in `config/presets/`.
3. **Improve documentation or prompts** in `prompts/` and `prompts/en/`.

## Local Development & Testing

```bash
git clone https://github.com/<your-fork>/paper-library-kit.git
cd paper-library-kit
pip install -e ".[all]"
python -m unittest discover -s tests -v
```

Before opening a pull request:
- Ensure `python -m py_compile init_library.py paper_library_kit/*.py papers/tools/*.py .claude/hooks/*.py` passes.
- Ensure `python -m unittest discover -s tests -v` passes with zero errors.
- Ensure `python examples/demo_build.py` still builds `examples/demo_evo_graph.html` cleanly if you touched card/graph tooling.
- Never include copyrighted PDFs, private API keys, or proprietary project data in PRs.
