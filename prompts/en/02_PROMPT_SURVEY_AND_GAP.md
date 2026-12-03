# Stage 1: Survey & Gap Discovery Prompts

---

## Prompt A: Broad Web / Deep Research Survey (Perplexity / Deep Research)

> **Post-processing**: Save the response as `survey_raw.md` and immediately run `plk verify survey_raw.md` (`python papers/tools/lit_search.py verify survey_raw.md`). Drop any row flagged `DOI 錯 (404)` or `DOI 錯（指到別篇）`.

```markdown
You are a research literature assistant for our project.

[Project Context]
<Describe your research problem, target metrics, hardware/dataset constraints, and baselines.>

[Task]
Survey recent high-impact papers (prioritize top venues from the last 5–8 years plus foundational works) across these 3 subtopics:
1. <Subtopic 1: e.g., SOTA architectures and benchmark comparison>
2. <Subtopic 2: e.g., Solutions to bottleneck X>
3. <Subtopic 3: e.g., Evaluation methods and failure modes>

[Strict Rules]
1. **Every paper must include a real, verifiable DOI (or arXiv DOI `10.48550/arxiv.XXXX.XXXXX`)**. Never guess or fabricate DOIs. If unavailable, state `"No DOI"` with an official URL.
2. Always include test conditions (dataset, scale, hardware, load) alongside every metric.
3. If no recent work addresses a subtopic, say so explicitly instead of padding the list.

[Output Format]
Provide a comparison table:
| # | Subtopic | First Author et al. | Year | Title | Venue | DOI | Core Method & Key Numbers (with conditions) | Why It Matters to Us (1 sentence) | Priority (High/Med/Low) |

Follow with a brief evolution summary and 3–5 excluded candidates with reasons.
```

---

## Prompt B: Gap-Driven Paper Selection (`gap_scan` + `cite_chain`)

> Run `plk gap` and `plk chain --top 50` first, then paste the output into this prompt to produce a <= 15-paper download batch (`wanted_batchN.md` + `ingest_bN.tsv`).

```markdown
Based on the attached `gap_scan` report and `cite_chain` candidates, curate the next download batch (<= 15 papers).

[Gap Report]
<Paste `plk gap` output>

[Rules]
1. Select 2–3 highly relevant papers per uncovered gap (total <= 15), ranked High/Med/Low.
2. Check `papers/triage/triage.tsv` (or run `plk search <keyword>`) to avoid duplicates already in the library.
3. Verify every DOI via Crossref/OpenAlex (`plk lit search "..." --src oa`).
4. Output `papers/triage/wanted_batchN.md` AND `papers/triage/ingest_bN.tsv` (`id\tfolder\tbatch\tdoi\tfirst_author\tyear\tvenue\ttitle`).
```
