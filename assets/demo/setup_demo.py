#!/usr/bin/env python3
"""Prepare a tiny library for recording the README demo GIF.

Usage:  python assets/demo/setup_demo.py [target_dir]   (default: ./plk_demo)
Then:   vhs assets/demo/demo.tape

Creates a fresh `plk init` project with two real papers (short excerpts) plus
two card files: one with a genuine verbatim quote, one with a fabricated quote.
"""
import shutil
import subprocess
import sys
from pathlib import Path

T = Path(sys.argv[1] if len(sys.argv) > 1 else "plk_demo").resolve()
if T.exists():
    shutil.rmtree(T)
subprocess.run(["plk", "init", str(T)], check=True, stdout=subprocess.DEVNULL)

PAPERS = {
    "A01": ("architecture", "A01_Vaswani_NeurIPS2017_Attention", "Attention Is All You Need",
            "Vaswani", 2017, "10.48550/arxiv.1706.03762",
            "Our big model achieves 28.4 BLEU on the WMT 2014 English-to-German translation task."),
    "A02": ("algorithms", "A02_Dao_NeurIPS2022_FlashAttention",
            "FlashAttention: Fast and Memory-Efficient Exact Attention",
            "Dao", 2022, "10.48550/arxiv.2205.14135",
            "FlashAttention trains Transformers faster than existing baselines: 3x speedup on GPT-2."),
}
ingest = ["id\tfolder\tbatch\tdoi\tfirst_author\tyear\tvenue\ttitle"]
for pid, (topic, folder, title, au, yr, doi, sent) in PAPERS.items():
    d = T / "papers" / topic / "ai_readable" / folder
    (d / "images").mkdir(parents=True, exist_ok=True)
    (d / "meta.yaml").write_text(
        f'title: "{title}"\nauthors: "{au} et al."\nvenue: "NeurIPS"\nyear: {yr}\n'
        f'doi: "{doi}"\npages: 1\npdf_file: "{pid}.pdf"\npdf_sha256: "0000"\n'
        f'pdf_location: "{topic}/pdf/{pid}.pdf"\n', encoding="utf-8")
    (d / f"{folder}.md").write_text(f"=== p.1 ===\n\n{sent}\n", encoding="utf-8")
    ingest.append(f"{pid}\tpapers/{topic}/ai_readable/{folder}\tB1#{pid[-2:]}\t{doi}\t{au}\t{yr}\tNeurIPS\t{title}")
(T / "papers/triage/ingest_b1.tsv").write_text("\n".join(ingest) + "\n", encoding="utf-8")


def card(quote, value):
    return f"""- id: A01
  relations: none[baseline]
  cat: Architecture
  title_short: Attention Is All You Need
  tier: core
  blocks: architecture
  process_v: WMT14
  reason: Baseline transformer
  symptoms: scalability
  problems: SYS-P01
  core_a: 3
  core_a_reason: Core baseline
  highlight: Pure self-attention
  use: Baseline
  infer: Needs long-context optimization
  kn:
    - v: "{value} BLEU @ WMT14 [Table 2]"
      src: "Table 2"
      q: "{quote}"
"""


(T / "fake_claim.yaml").write_text(card("Our model reaches 35.0 BLEU, beating all prior work by a wide margin.", "35.0"), encoding="utf-8")
(T / "real_claim.yaml").write_text(card(PAPERS["A01"][6], "28.4"), encoding="utf-8")
print(f"Demo library ready: {T}")
