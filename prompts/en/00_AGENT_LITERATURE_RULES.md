# Strict Literature Reading & Verification Rules (Anti-Hallucination Guardrails)

> Paste this into your project's `AGENTS.md` or `CLAUDE.md`, or append it to prompts sent to helper AI agents reading papers.
> Goal: Prevent LLMs from mixing general domain knowledge with what a paper actually states, and make every claim verifiable in seconds.

## 1. Every Claim Must Include a Verifiable Location
1. Cite the **relative file path and line range** in the repository, e.g.:
   `papers/algorithms/ai_readable/M01_Yao_ICLR2023_ReAct/M01_Yao_ICLR2023_ReAct.md` L42–L49, plus the nearest page marker (`=== p.3 ===`).
2. Attach a **verbatim English quote (<= 25 words)** inside `«...»` for every key number or finding. If no verbatim quote exists in the text, the paper did not say it — **do not include it**.
3. Verify every quote via grep/search in the AI-readable `.md` before replying. Summaries from memory or abstracts alone do not count unless explicitly labeled.

## 2. Strictly Separate Three Source Categories
- **[Source / 原文]**: Explicitly stated in the paper/book, with `path:line`, `p.N`, and a verbatim quote.
- **[Inference / 推論]**: Engineering or research extrapolation to your own project, stating which `[Source]` item it derives from and how.
- **[General Knowledge / 一般經驗]**: Standard textbook/domain conventions not verified in the current paper. Must be placed in a separate section titled `"General Engineering Context (Not Verified in This Paper)"`.
- Never blend "the paper says" and "common practice" in the same bullet.

## 3. Numbers and Units
- Keep numbers and units exact as written; **do not convert units silently**.
- Format: `<value> <unit> @ <condition> [§/Fig/Table/p.N] «verbatim quote»`.
- If a figure is unreadable or blurry, write `"figure unreadable"` — never guess values from plots.

## 4. Report Missing Topics Explicitly
- If the requested topic is absent, write `"Not mentioned in this paper"` rather than filling the gap with general knowledge.

## 5. End with a Self-Check Table
| Item | Category (Source / Inference / General) | File:Lines (Page) | Verbatim Verified (Yes / No) |
|---|---|---|---|

Any row marked `No` must be removed from the `[Source]` section.
