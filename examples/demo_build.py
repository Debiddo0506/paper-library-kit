#!/usr/bin/env python3
"""Build a 15-paper real-metadata Demo Library (AI Coding Agents, RAG & Hallucination Verification)
and compile `examples/demo_evo_graph.html` for browser preview / GitHub Pages.

Usage:
  python examples/demo_build.py
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# 15 real papers (metadata & verbatim abstract excerpts verified via OpenAlex / Crossref)
DEMO_PAPERS = [
    {
        "id": "T01", "topic": "architecture", "folder": "T01_Vaswani_NeurIPS2017_Transformer",
        "author": "Ashish Vaswani", "year": 2017, "venue": "NeurIPS",
        "doi": "10.48550/arxiv.1706.03762",
        "title": "Attention Is All You Need",
        "blocks": "architecture;theory", "symptoms": "scalability;baseline-comparison",
        "problems": "SYS-P01", "core_a": 3, "relations": "none[Foundational Transformer architecture]",
        "kv": "28.4 BLEU @ WMT 2014 English-to-German [Abstract]", "src": "Abstract",
        "q": "Our model achieves 28.4 BLEU on the WMT 2014 English-to-German translation task",
        "abstract": (
            "We propose a new simple network architecture, the Transformer, based solely on attention mechanisms, "
            "dispensing with recurrence and convolutions entirely. Our model achieves 28.4 BLEU on the WMT 2014 "
            "English-to-German translation task, improving over the existing best results, including ensembles by over 2 BLEU. "
            "On the WMT 2014 English-to-French translation task, our model establishes a new single-model state-of-the-art "
            "BLEU score of 41.8 after training for 3.5 days on eight GPUs."
        ),
        "refs": "",
    },
    {
        "id": "T02", "topic": "architecture", "folder": "T02_Lewis_NeurIPS2020_RAG",
        "author": "Patrick Lewis", "year": 2020, "venue": "NeurIPS",
        "doi": "10.48550/arxiv.2005.11401",
        "title": "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
        "blocks": "architecture;modeling", "symptoms": "generalization-gap;failure-mode",
        "problems": "SYS-P02", "core_a": 3, "relations": "builds_on:T01[§1,ref1]",
        "kv": "parametric + non-parametric memory @ open-domain QA [Abstract]", "src": "Abstract",
        "q": "models which combine pre-trained parametric and non-parametric memory for language generation",
        "abstract": (
            "We explore a general-purpose fine-tuning recipe for retrieval-augmented generation (RAG) -- models which "
            "combine pre-trained parametric and non-parametric memory for language generation. We fine-tune and evaluate "
            "our models on a wide range of knowledge-intensive NLP tasks and set the state-of-the-art on three open domain QA tasks, "
            "outperforming parametric seq2seq models and task-specific retrieve-and-extract architectures."
        ),
        "refs": "[1] A. Vaswani et al., \"Attention Is All You Need,\" NeurIPS, 2017.\n",
    },
    {
        "id": "T03", "topic": "architecture", "folder": "T03_Wei_NeurIPS2022_ChainOfThought",
        "author": "Jason Wei", "year": 2022, "venue": "NeurIPS",
        "doi": "10.52202/068431-1800",
        "title": "Chain-Of-Thought Prompting Elicits Reasoning in Large Language Models",
        "blocks": "theory;modeling", "symptoms": "accuracy-tradeoff;baseline-comparison",
        "problems": "SYS-P03", "core_a": 3, "relations": "builds_on:T01[§1,ref1]",
        "kv": "540 B @ parameter LLM with 8 CoT exemplars on GSM8K [Abstract]", "src": "Abstract",
        "q": "prompting a 540B-parameter language model with just eight chain of thought exemplars achieves state of the art accuracy on the GSM8K benchmark",
        "abstract": (
            "We explore how generating a chain of thought -- a series of intermediate reasoning steps -- significantly improves "
            "the ability of large language models to perform complex reasoning. For instance, prompting a 540B-parameter language "
            "model with just eight chain of thought exemplars achieves state of the art accuracy on the GSM8K benchmark of math word "
            "problems, surpassing even finetuned GPT-3 with a verifier."
        ),
        "refs": "[1] A. Vaswani et al., \"Attention Is All You Need,\" NeurIPS, 2017.\n",
    },
    {
        "id": "M01", "topic": "algorithms", "folder": "M01_Yao_ICLR2023_ReAct",
        "author": "Shunyu Yao", "year": 2023, "venue": "ICLR",
        "doi": "10.48550/arxiv.2210.03629",
        "title": "ReAct: Synergizing Reasoning and Acting in Language Models",
        "blocks": "algorithm;control", "symptoms": "failure-mode;accuracy-tradeoff",
        "problems": "SYS-P02;SYS-P03", "core_a": 3, "relations": "improves:T03[§1,ref1]",
        "kv": "34 % @ ALFWorld success rate gain over baselines [Abstract]", "src": "Abstract",
        "q": "ReAct outperforms imitation and reinforcement learning methods by an absolute success rate of 34% and 10% respectively",
        "abstract": (
            "ReAct overcomes issues of hallucination and error propagation prevalent in chain-of-thought reasoning by interacting "
            "with a simple Wikipedia API, and generates human-like task-solving trajectories that are more interpretable than baselines "
            "without reasoning traces. On two interactive decision making benchmarks (ALFWorld and WebShop), ReAct outperforms "
            "imitation and reinforcement learning methods by an absolute success rate of 34% and 10% respectively."
        ),
        "refs": "[1] J. Wei et al., \"Chain-Of-Thought Prompting Elicits Reasoning in Large Language Models,\" NeurIPS, 2022.\n",
    },
    {
        "id": "M02", "topic": "algorithms", "folder": "M02_Schick_NeurIPS2023_Toolformer",
        "author": "Timo Schick", "year": 2023, "venue": "NeurIPS",
        "doi": "10.52202/075280-2997",
        "title": "Toolformer: Language Models Can Teach Themselves to Use Tools",
        "blocks": "algorithm;modeling", "symptoms": "generalization-gap;latency-overhead",
        "problems": "SYS-P03", "core_a": 2, "relations": "builds_on:M01[§2,ref1]",
        "kv": "self-supervised API tool selection @ zero-shot tasks [Abstract]", "src": "Abstract",
        "q": "We introduce Toolformer, a model trained to decide which APIs to call, when to call them, what arguments to pass",
        "abstract": (
            "We introduce Toolformer, a model trained to decide which APIs to call, when to call them, what arguments to pass, "
            "and how to best incorporate the results into future token prediction. This is done in a self-supervised way, requiring "
            "nothing more than a handful of demonstrations for each API."
        ),
        "refs": "[1] S. Yao et al., \"ReAct: Synergizing Reasoning and Acting in Language Models,\" ICLR, 2023.\n",
    },
    {
        "id": "M03", "topic": "algorithms", "folder": "M03_Asai_ICLR2024_SelfRAG",
        "author": "Akari Asai", "year": 2024, "venue": "ICLR",
        "doi": "10.48550/arxiv.2310.11511",
        "title": "Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection",
        "blocks": "algorithm;optimization", "symptoms": "accuracy-tradeoff;failure-mode",
        "problems": "SYS-P02", "core_a": 3, "relations": "improves:T02[§1,ref1];builds_on:M02[§2,ref2]",
        "kv": "7 B @ adaptive reflection-token LM size [Abstract]", "src": "Abstract",
        "q": "Experiments show that Self-RAG (7B and 13B parameters) significantly outperforms state-of-the-art LLMs and retrieval-augmented models",
        "abstract": (
            "We introduce a new framework called Self-Reflective Retrieval-Augmented Generation (Self-RAG) that enhances an LM's "
            "quality and factuality through retrieval and self-reflection. Experiments show that Self-RAG (7B and 13B parameters) "
            "significantly outperforms state-of-the-art LLMs and retrieval-augmented models on a diverse set of tasks."
        ),
        "refs": (
            "[1] P. Lewis et al., \"Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,\" NeurIPS, 2020.\n"
            "[2] T. Schick et al., \"Toolformer: Language Models Can Teach Themselves to Use Tools,\" NeurIPS, 2023.\n"
        ),
    },
    {
        "id": "M04", "topic": "algorithms", "folder": "M04_Edge_arXiv2024_GraphRAG",
        "author": "Darren Edge", "year": 2024, "venue": "arXiv",
        "doi": "10.48550/arxiv.2404.16130",
        "title": "From Local to Global: A Graph RAG Approach to Query-Focused Summarization",
        "blocks": "algorithm;architecture", "symptoms": "scalability;generalization-gap",
        "problems": "SYS-P02", "core_a": 3, "relations": "improves:T02[§1,ref1];tradeoff:M03[§4]",
        "kv": "1 million token @ global sensemaking corpus scale [Abstract]", "src": "Abstract",
        "q": "For a class of global sensemaking questions over datasets in the 1 million token range, we show that GraphRAG leads to substantial improvements",
        "abstract": (
            "Our approach uses an LLM to build a graph index in two stages: first, to derive an entity knowledge graph from the "
            "source documents, then to pregenerate community summaries for all groups of closely related entities. For a class of "
            "global sensemaking questions over datasets in the 1 million token range, we show that GraphRAG leads to substantial "
            "improvements over a conventional RAG baseline."
        ),
        "refs": "[1] P. Lewis et al., \"Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,\" NeurIPS, 2020.\n",
    },
    {
        "id": "M05", "topic": "algorithms", "folder": "M05_Yan_AACL2026_CRAG",
        "author": "Shi-Qi Yan", "year": 2026, "venue": "Findings of AACL",
        "doi": "10.18653/2026.findings-aacl.151",
        "title": "Corrective Retrieval Augmented Generation",
        "blocks": "algorithm;control", "symptoms": "failure-mode;noise-robustness",
        "problems": "SYS-P02", "core_a": 2, "relations": "improves:T02[§1,ref1];builds_on:M03[§2,ref2]",
        "kv": "five datasets @ plug-and-play retrieval correction evaluation", "src": "Abstract",
        "q": "Experiments on five datasets demonstrate that CRAG outperforms previous approaches",
        "abstract": (
            "We propose Corrective Retrieval Augmented Generation (CRAG), an autonomous agent that dynamically corrects and refines "
            "the retrieval content. Experiments on five datasets demonstrate that CRAG outperforms previous approaches, while its "
            "autonomous decision-making capabilities improve tool-calling efficiency and retrieval context quality."
        ),
        "refs": (
            "[1] P. Lewis et al., \"Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,\" NeurIPS, 2020.\n"
            "[2] A. Asai et al., \"Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection,\" ICLR, 2024.\n"
        ),
    },
    {
        "id": "I01", "topic": "implementation", "folder": "I01_Dao_NeurIPS2022_FlashAttention",
        "author": "Tri Dao", "year": 2022, "venue": "NeurIPS",
        "doi": "10.48550/arxiv.2205.14135",
        "title": "FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness",
        "blocks": "implementation;hardware", "symptoms": "memory-footprint;latency-overhead;hardware-efficiency",
        "problems": "SYS-P01", "core_a": 3, "relations": "improves:T01[§1,ref1]",
        "kv": "15 % @ wall-clock speedup on BERT-large seq 512 [Abstract]", "src": "Abstract",
        "q": "15% end-to-end wall-clock speedup on BERT-large (seq. length 512) compared to the MLPerf 1.1 training speed record",
        "abstract": (
            "We propose FlashAttention, an IO-aware exact attention algorithm that uses tiling to reduce the number of memory "
            "reads/writes between GPU high bandwidth memory (HBM) and GPU on-chip SRAM. FlashAttention trains Transformers faster "
            "than existing baselines: 15% end-to-end wall-clock speedup on BERT-large (seq. length 512) compared to the MLPerf 1.1 "
            "training speed record, 3x speedup on GPT-2 (seq. length 1K), and 61.4% accuracy on Path-X (seq. length 16K)."
        ),
        "refs": "[1] A. Vaswani et al., \"Attention Is All You Need,\" NeurIPS, 2017.\n",
    },
    {
        "id": "I02", "topic": "implementation", "folder": "I02_Liu_ICLR2024_RingAttention",
        "author": "Hao Liu", "year": 2024, "venue": "ICLR",
        "doi": "10.48550/arxiv.2310.01889",
        "title": "Ring Attention with Blockwise Transformers for Near-Infinite Context",
        "blocks": "implementation;deployment", "symptoms": "scalability;memory-footprint",
        "problems": "SYS-P01", "core_a": 3, "relations": "builds_on:I01[§2,ref1];improves:T01[§1,ref2]",
        "kv": "millions of tokens @ multi-device blockwise context [Abstract]", "src": "Abstract",
        "q": "demonstrate the effectiveness of our approach in allowing millions of tokens context size and improving performance",
        "abstract": (
            "We present a novel approach, Ring Attention with Blockwise Transformers (Ring Attention), which leverages blockwise "
            "computation of self-attention and feedforward to distribute long sequences across multiple devices. Extensive experiments "
            "demonstrate the effectiveness of our approach in allowing millions of tokens context size and improving performance."
        ),
        "refs": (
            "[1] T. Dao et al., \"FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness,\" NeurIPS, 2022.\n"
            "[2] A. Vaswani et al., \"Attention Is All You Need,\" NeurIPS, 2017.\n"
        ),
    },
    {
        "id": "I03", "topic": "implementation", "folder": "I03_Jimenez_ICLR2024_SWEBench",
        "author": "Carlos E. Jimenez", "year": 2024, "venue": "ICLR",
        "doi": "10.48550/arxiv.2310.06770",
        "title": "SWE-bench: Can Language Models Resolve Real-World GitHub Issues?",
        "blocks": "benchmark;measurement", "symptoms": "baseline-comparison;failure-mode",
        "problems": "SYS-P03", "core_a": 3, "relations": "builds_on:M01[§2,ref1]",
        "kv": "1.96 % @ Claude 2 resolved rate on 2,294 GitHub issues [Abstract]", "src": "Abstract",
        "q": "The best-performing model, Claude 2, is able to solve a mere 1.96% of the issues.",
        "abstract": (
            "We introduce SWE-bench, an evaluation framework consisting of 2,294 software engineering problems drawn from real GitHub "
            "issues and corresponding pull requests across 12 popular Python repositories. The best-performing model, Claude 2, is "
            "able to solve a mere 1.96% of the issues."
        ),
        "refs": "[1] S. Yao et al., \"ReAct: Synergizing Reasoning and Acting in Language Models,\" ICLR, 2023.\n",
    },
    {
        "id": "I04", "topic": "implementation", "folder": "I04_Yang_NeurIPS2024_SWEAgent",
        "author": "John Yang", "year": 2024, "venue": "NeurIPS",
        "doi": "10.52202/079017-1601",
        "title": "SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering",
        "blocks": "implementation;deployment", "symptoms": "accuracy-tradeoff;baseline-comparison",
        "problems": "SYS-P03", "core_a": 3, "relations": "improves:I03[§1,ref1];builds_on:M01[§2,ref2]",
        "kv": "12.5 % @ SWE-bench pass@1 with custom ACI [Abstract]", "src": "Abstract",
        "q": "achieving state-of-the-art performance on both with a pass@1 rate of 12.5% and 87.7%, respectively",
        "abstract": (
            "We introduce SWE-agent: a system that facilitates LM agents to autonomously use computers to solve software engineering "
            "tasks. We evaluate SWE-agent on SWE-bench and HumanEvalFix, achieving state-of-the-art performance on both with a "
            "pass@1 rate of 12.5% and 87.7%, respectively, far exceeding the previous state-of-the-art achieved with non-interactive LMs."
        ),
        "refs": (
            "[1] C. E. Jimenez et al., \"SWE-bench: Can Language Models Resolve Real-World GitHub Issues?,\" ICLR, 2024.\n"
            "[2] S. Yao et al., \"ReAct: Synergizing Reasoning and Acting in Language Models,\" ICLR, 2023.\n"
        ),
    },
    {
        "id": "S01", "topic": "survey", "folder": "S01_Manakul_EMNLP2023_SelfCheckGPT",
        "author": "Potsawee Manakul", "year": 2023, "venue": "EMNLP",
        "doi": "10.18653/v1/2023.emnlp-main.557",
        "title": "SelfCheckGPT: Zero-Resource Black-Box Hallucination Detection for Generative Large Language Models",
        "blocks": "robustness;reliability", "symptoms": "failure-mode;noise-robustness",
        "problems": "SYS-P02", "core_a": 2, "relations": "builds_on:T01[§1]",
        "kv": "zero-resource black-box sampling @ hallucination detection [Abstract]", "src": "Abstract",
        "q": "simple sampling-based approach that can be used to fact-check the responses of black-box models in a zero-resource fashion",
        "abstract": (
            "In this work, we propose SelfCheckGPT, a simple sampling-based approach that can be used to fact-check the responses of "
            "black-box models in a zero-resource fashion, i.e. without an external database. We show that our approach has "
            "considerably higher AUC-PR scores in sentence-level hallucination detection."
        ),
        "refs": "",
    },
    {
        "id": "S02", "topic": "survey", "folder": "S02_Min_EMNLP2023_FActScore",
        "author": "Sewon Min", "year": 2023, "venue": "EMNLP",
        "doi": "10.18653/v1/2023.emnlp-main.741",
        "title": "FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation",
        "blocks": "robustness;measurement", "symptoms": "failure-mode;accuracy-tradeoff",
        "problems": "SYS-P02", "core_a": 3, "relations": "tradeoff:S01[§2,ref1];builds_on:T02[§2]",
        "kv": "58 % @ ChatGPT atomic factual precision on biographies [Abstract]", "src": "Abstract",
        "q": "report new analysis demonstrating the need for such a fine-grained score (e.g., ChatGPT only achieves 58%).",
        "abstract": (
            "We introduce FACTSCORE, a new evaluation that breaks a generation into a series of atomic facts and computes the "
            "percentage of atomic facts supported by a reliable knowledge source. We report new analysis demonstrating the need for "
            "such a fine-grained score (e.g., ChatGPT only achieves 58%). We also introduce an automated model that estimates "
            "FACTSCORE using retrieval and a strong language model, with less than a 2% error rate."
        ),
        "refs": "[1] P. Manakul et al., \"SelfCheckGPT,\" EMNLP, 2023.\n",
    },
    {
        "id": "S03", "topic": "survey", "folder": "S03_Dhuliawala_arXiv2023_CoVe",
        "author": "Shehzaad Dhuliawala", "year": 2023, "venue": "arXiv",
        "doi": "10.48550/arxiv.2309.11495",
        "title": "Chain-of-Verification Reduces Hallucination in Large Language Models",
        "blocks": "robustness;reliability", "symptoms": "failure-mode;accuracy-tradeoff",
        "problems": "SYS-P02", "core_a": 3, "relations": "builds_on:T03[§1,ref1];tradeoff:S02[§2,ref2]",
        "kv": "factored verification @ Wikidata & MultiSpanQA", "src": "Abstract",
        "q": "answers those questions independently so the answers are not biased by other responses",
        "abstract": (
            "We develop the Chain-of-Verification (CoVe) method whereby the model first (i) drafts an initial response; then "
            "(ii) plans verification questions to fact-check its draft; (iii) answers those questions independently so the answers "
            "are not biased by other responses; and (iv) generates its final verified response."
        ),
        "refs": (
            "[1] J. Wei et al., \"Chain-Of-Thought Prompting Elicits Reasoning in Large Language Models,\" NeurIPS, 2022.\n"
            "[2] S. Min et al., \"FActScore,\" EMNLP, 2023.\n"
        ),
    },
    {
        "id": "S04", "topic": "survey", "folder": "S04_Li_NAACL2024_SelfChecker",
        "author": "Miaoran Li", "year": 2024, "venue": "Findings of NAACL",
        "doi": "10.18653/v1/2024.findings-naacl.12",
        "title": "Self-Checker: Plug-and-Play Modules for Fact-Checking with Large Language Models",
        "blocks": "robustness;ablation", "symptoms": "failure-mode;generalization-gap",
        "problems": "SYS-P02", "core_a": 2, "relations": "builds_on:S02[§2,ref1];builds_on:M01[§2,ref2]",
        "kv": "few-shot plug-and-play @ BingCheck dataset [Abstract]", "src": "Abstract",
        "q": "we introduce Self-Checker, a plug-and-play framework that harnesses LLMs for efficient and rapid fact-checking in a few-shot manner.",
        "abstract": (
            "In this paper, we introduce Self-Checker, a plug-and-play framework that harnesses LLMs for efficient and rapid "
            "fact-checking in a few-shot manner. We also present the BingCheck dataset, specifically designed for fact-checking "
            "texts generated by LLMs."
        ),
        "refs": (
            "[1] S. Min et al., \"FActScore,\" EMNLP, 2023.\n"
            "[2] S. Yao et al., \"ReAct: Synergizing Reasoning and Acting in Language Models,\" ICLR, 2023.\n"
        ),
    },
]

DEMO_PROBLEMS = """# Research Problems (Demo: AI Agents & Hallucination Control)

### SYS-P01 Long-context attention memory and latency bottleneck (Solved by IO-aware / distributed methods)
- **Symptoms**: `scalability`, `memory-footprint`, `latency-overhead`, `hardware-efficiency`

### SYS-P02 LLM factual hallucination and unverified citations in generation (Open)
- **Symptoms**: `failure-mode`, `noise-robustness`, `accuracy-tradeoff`

### SYS-P03 Autonomous software engineering reasoning & tool-use reliability (Open)
- **Symptoms**: `baseline-comparison`, `generalization-gap`, `failure-mode`
"""


def build_demo_project(tmp: Path, source_root: Path | None = None, build_html: bool = True) -> Path:
    src_root = source_root or ROOT
    tmp.mkdir(parents=True, exist_ok=True)
    for item in src_root.iterdir():
        if item.name in (".git", "tests", "examples", ".github", "__pycache__", "paper_library_kit", ".pytest_cache"):
            continue
        dst = tmp / item.name
        if item.is_dir():
            if not dst.exists():
                shutil.copytree(item, dst)
        elif not dst.exists():
            shutil.copy2(item, dst)

    cfg_p = tmp / "config/paper_config.yaml"
    cfg_txt = cfg_p.read_text(encoding="utf-8")
    cfg_txt = cfg_txt.replace("My-Research-Project", "AI-Agents-RAG-Demo")
    cfg_txt = cfg_txt.replace("~/Desktop/my_papers_pdf", (tmp / "pdf_archive").as_posix())
    cfg_txt = cfg_txt.replace(r"C:\\Users\\YourName\\Desktop\\my_papers_pdf", (tmp / "pdf_archive").as_posix())
    cfg_p.write_text(cfg_txt, encoding="utf-8")
    (tmp / "docs/research_problems.md").write_text(DEMO_PROBLEMS, encoding="utf-8")

    subprocess.run([sys.executable, "init_library.py"], cwd=tmp, check=True, stdout=subprocess.DEVNULL)

    ingest_lines = ["id\tfolder\tbatch\tdoi\tfirst_author\tyear\tvenue\ttitle"]
    yaml_lines = []
    for p in DEMO_PAPERS:
        folder = f"papers/{p['topic']}/ai_readable/{p['folder']}"
        d = tmp / folder
        (d / "images").mkdir(parents=True, exist_ok=True)
        (d / "meta.yaml").write_text(
            f"title: {json.dumps(p['title'])}\n"
            f"authors: {json.dumps(p['author'])}\n"
            f"venue: {json.dumps(p['venue'])}\n"
            f"year: {p['year']}\n"
            f"doi: {json.dumps(p['doi'])}\n"
            f"pages: 1\n"
            f"pdf_file: {json.dumps(p['id'] + '.pdf')}\n"
            f"pdf_sha256: \"demo\"\n"
            f"pdf_location: {json.dumps(p['topic'] + '/pdf/' + p['id'] + '.pdf')}\n",
            encoding="utf-8",
        )
        md_name = f"{p['folder']}.md"
        ref_sec = f"\n# References\n{p['refs']}" if p["refs"] else ""
        (d / md_name).write_text(f"=== p.1 ===\n\n{p['abstract']}\n{ref_sec}", encoding="utf-8")
        ingest_lines.append(
            f"{p['id']}\t{folder}\tdemo#1\t{p['doi']}\t{p['author']}\t{p['year']}\t{p['venue']}\t{p['title']}"
        )
        yaml_lines.append(
            f"- id: {p['id']}\n"
            f"  relations: {json.dumps(p['relations'])}\n"
            f"  cat: {json.dumps(p['topic'])}\n"
            f"  title_short: {json.dumps(p['title'][:45])}\n"
            f"  tier: core\n"
            f"  blocks: {json.dumps(p['blocks'])}\n"
            f"  process_v: {json.dumps(p['venue'] + ' ' + str(p['year']))}\n"
            f"  reason: {json.dumps(p['title'][:35])}\n"
            f"  symptoms: {json.dumps(p['symptoms'])}\n"
            f"  problems: {json.dumps(p['problems'])}\n"
            f"  core_a: {p['core_a']}\n"
            f"  core_a_reason: {json.dumps(p['title'])}\n"
            f"  highlight: {json.dumps(p['kv'])}\n"
            f"  use: |\n    {p['abstract']}\n"
            f"  infer: |\n    Demonstrates verifiable citation and metric extraction.\n"
            f"  kn:\n"
            f"    - v: {json.dumps(p['kv'])}\n"
            f"      src: {json.dumps(p['src'])}\n"
            f"      q: {json.dumps(p['q'])}\n"
        )

    (tmp / "papers/triage/ingest_demo.tsv").write_text("\n".join(ingest_lines) + "\n", encoding="utf-8")
    (tmp / "papers/triage/cards_demo.yaml").write_text("\n".join(yaml_lines), encoding="utf-8")
    subprocess.run(
        [sys.executable, "papers/tools/cards_from_yaml.py", "papers/triage/cards_demo.yaml",
         "--ingest", "papers/triage/ingest_demo.tsv", "--source", "demo"],
        cwd=tmp, check=True, stdout=subprocess.DEVNULL,
    )
    subprocess.run([sys.executable, "papers/tools/check_core_tags.py", "papers/triage/core_tags.tsv"], cwd=tmp, check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, "papers/tools/check_relations.py"], cwd=tmp, check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, "papers/tools/cite_audit.py", "--offline"], cwd=tmp, check=True, stdout=subprocess.DEVNULL)
    if build_html:
        subprocess.run([sys.executable, "papers/tools/evo_graph.py", "check"], cwd=tmp, check=True, stdout=subprocess.DEVNULL)
        subprocess.run([sys.executable, "papers/tools/evo_graph.py", "build"], cwd=tmp, check=True, stdout=subprocess.DEVNULL)
    return tmp


def main():
    tmp = Path(tempfile.mkdtemp(prefix="plk_demo_"))
    try:
        build_demo_project(tmp, source_root=ROOT, build_html=True)
        out_html = ROOT / "examples" / "demo_evo_graph.html"
        out_html.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tmp / "papers/triage/evo_graph.html", out_html)
        print(f"16-paper Demo HTML generated: {out_html}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
