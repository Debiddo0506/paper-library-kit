# Research Problems & Solutions (ML / LLM Systems Preset)

> Problem IDs here (`### ML-P01`, etc.) are indexed automatically by `plk search`, `plk gap`, `plk check`, and `paper_hint.py`.

### ML-P01 Long-context KV-cache memory explosion & TTFT latency overhead (open)
- **Symptom**: Above 32K context length, KV-cache footprint saturates single-GPU HBM and time-to-first-token (TTFT) degrades > 4x.
- **Mechanisms**: `kv-cache-bloat`, `latency-overhead`, `long-context-degradation`
- **Literature comparison**: *(Run `plk search ML-P01` after ingesting cards)*
- **Status**: open

### ML-P02 Factual hallucination and citation fabrication in tool-augmented RAG (open)
- **Symptom**: Models paraphrase numeric table entries inaccurately or invent plausible-looking DOIs/citations when retrieved snippets are noisy.
- **Mechanisms**: `hallucination-rate`, `retrieval-noise`, `tool-use-failure`
- **Literature comparison**: *(Run `plk search ML-P02`)*
- **Status**: open

### ML-P03 Accuracy drop under sub-4-bit weight/activation quantization (open)
- **Symptom**: Activation outliers trigger perplexity spikes and downstream reasoning drops when compressing 7B–70B checkpoints to INT4.
- **Mechanisms**: `quantization-drop`, `ablation-study`, `throughput-bottleneck`
- **Literature comparison**: *(Run `plk search ML-P03`)*
- **Status**: open
