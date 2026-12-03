#!/usr/bin/env python3
"""建立 4 篇公開範例論文的 Demo 庫並輸出可直接在瀏覽器開啟的 examples/demo_evo_graph.html。

用法：
  python examples/demo_build.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    tmp = Path(tempfile.mkdtemp(prefix="plk_demo_"))
    try:
        for item in ROOT.iterdir():
            if item.name in (".git", "tests", "examples", ".github", "__pycache__"):
                continue
            dst = tmp / item.name
            if item.is_dir():
                shutil.copytree(item, dst)
            else:
                shutil.copy2(item, dst)

        cfg_p = tmp / "config/paper_config.yaml"
        cfg_p.write_text(
            cfg_p.read_text(encoding="utf-8").replace("~/Desktop/my_papers_pdf", str(tmp / "pdf_archive")),
            encoding="utf-8",
        )
        subprocess.run([sys.executable, "init_library.py"], cwd=tmp, check=True)

        demos = [
            ("A01", "papers/architecture/ai_readable/A01_Vaswani_NeurIPS2017_Transformer", "Vaswani", 2017, "NeurIPS",
             "10.48550/arxiv.1706.03762", "Attention Is All You Need", "architecture;algorithm",
             "scalability;latency-overhead", "SYS-P01", 3, "none[Transformer opening baseline]",
             "Our big model achieves 28.4 BLEU on the WMT 2014 English-to-German translation task.",
             "28.4 BLEU @ WMT14 [Table 2]", "Table 2", ""),
            ("A02", "papers/algorithms/ai_readable/A02_Kitaev_ICLR2020_Reformer", "Kitaev", 2020, "ICLR",
             "10.48550/arxiv.2001.04451", "Reformer: The Efficient Transformer", "algorithm;architecture",
             "memory-footprint;scalability", "SYS-P01", 2, "builds_on:A01[§1,ref1];tradeoff:A03[§4]",
             "Reformer reduces attention complexity from O(L^2) to O(L log L) via LSH attention [1].",
             "O(L log L) @ LSH attention [§2]", "§2",
             "[1] A. Vaswani et al., \"Attention Is All You Need,\" NeurIPS, 2017.\n"),
            ("A03", "papers/algorithms/ai_readable/A03_Dao_NeurIPS2022_FlashAttention", "Dao", 2022, "NeurIPS",
             "10.48550/arxiv.2205.14135", "FlashAttention: Fast and Memory-Efficient Exact Attention", "algorithm;implementation",
             "memory-footprint;latency-overhead", "SYS-P01", 3, "improves:A01[§1,ref1];tradeoff:A02[§2,ref2]",
             "FlashAttention achieves 3x speedup over standard attention [1] while remaining exact unlike sparse approximations [2].",
             "3 x @ GPT-2 [§1]", "§1",
             "[1] A. Vaswani et al., \"Attention Is All You Need,\" NeurIPS, 2017.\n[2] N. Kitaev et al., \"Reformer: The Efficient Transformer,\" ICLR, 2020.\n"),
            ("A04", "papers/implementation/ai_readable/A04_Liu_ICLR2024_RingAttention", "Liu", 2024, "ICLR",
             "10.48550/arxiv.2310.01889", "Ring Attention with Blockwise Transformers", "implementation;algorithm",
             "scalability;memory-footprint", "SYS-P01", 3, "builds_on:A03[§2,ref1];improves:A01[§1,ref2]",
             "Ring Attention scales context length beyond 1000000 tokens across multiple devices using FlashAttention [1] blocks over standard attention [2].",
             "1000000 tokens @ multi-device context [§4]", "§4",
             "[1] T. Dao et al., \"FlashAttention: Fast and Memory-Efficient Exact Attention,\" NeurIPS, 2022.\n"
             "[2] A. Vaswani et al., \"Attention Is All You Need,\" NeurIPS, 2017.\n"),
        ]

        import json
        ingest_lines = ["id\tfolder\tbatch\tdoi\tfirst_author\tyear\tvenue\ttitle"]
        yaml_lines = []
        for pid, folder, auth, yr, ven, doi, title, blks, sym, prob, core_a, rel, body, kv, src, refs in demos:
            d = tmp / folder
            (d / "images").mkdir(parents=True, exist_ok=True)
            (d / "meta.yaml").write_text(
                f'title: {json.dumps(title)}\nauthors: {json.dumps(auth + " et al.")}\nvenue: {json.dumps(ven)}\nyear: {yr}\ndoi: {json.dumps(doi)}\n'
                f'pages: 1\npdf_file: "{pid}.pdf"\npdf_sha256: "demo"\npdf_location: "demo/{pid}.pdf"\n',
                encoding="utf-8",
            )
            md_name = Path(folder).name + ".md"
            ref_sec = f"\n# References\n{refs}" if refs else ""
            (d / md_name).write_text(f"=== p.1 ===\n\n{body}\n{ref_sec}", encoding="utf-8")
            ingest_lines.append(f"{pid}\t{folder}\tdemo#1\t{doi}\t{auth}\t{yr}\t{ven}\t{title}")
            yaml_lines.append(
                f"- id: {pid}\n  relations: {json.dumps(rel)}\n  cat: Demo\n  title_short: {json.dumps(title[:40])}\n"
                f"  tier: core\n  blocks: {json.dumps(blks)}\n  process_v: Demo\n  reason: {json.dumps(title[:30])}\n"
                f"  symptoms: {json.dumps(sym)}\n  problems: {json.dumps(prob)}\n  core_a: {core_a}\n"
                f"  core_a_reason: {json.dumps(title)}\n  highlight: {json.dumps(body[:60])}\n"
                f"  use: |\n    {body}\n  infer: |\n    Demo inference.\n  kn:\n"
                f'    - v: {json.dumps(kv)}\n      src: {json.dumps(src)}\n      q: {json.dumps(body)}\n'
            )

        (tmp / "papers/triage/ingest_demo.tsv").write_text("\n".join(ingest_lines) + "\n", encoding="utf-8")
        (tmp / "papers/triage/cards_demo.yaml").write_text("\n".join(yaml_lines), encoding="utf-8")
        subprocess.run([sys.executable, "papers/tools/cards_from_yaml.py", "papers/triage/cards_demo.yaml",
                        "--ingest", "papers/triage/ingest_demo.tsv", "--source", "demo"], cwd=tmp, check=True)
        subprocess.run([sys.executable, "papers/tools/check_core_tags.py", "papers/triage/core_tags.tsv"], cwd=tmp, check=True)
        subprocess.run([sys.executable, "papers/tools/cite_audit.py", "--offline"], cwd=tmp, check=True)
        subprocess.run([sys.executable, "papers/tools/evo_graph.py", "build"], cwd=tmp, check=True)

        out_html = ROOT / "examples" / "demo_evo_graph.html"
        out_html.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tmp / "papers/triage/evo_graph.html", out_html)
        print(f"Demo HTML generated: {out_html}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
