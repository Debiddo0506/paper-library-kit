# Research Problems & Solutions (Bioinformatics / Computational Biology Preset)

> Problem IDs here (`### BIO-P01`, etc.) are indexed automatically by `plk search`, `plk gap`, `plk check`, and `paper_hint.py`.

### BIO-P01 Single-cell integration over-correction erasing rare biological states (open)
- **Symptom**: Batch-correction embeddings collapse technical donor variance but merge rare progenitor or disease-specific subclusters.
- **Mechanisms**: `batch-effect-confounding`, `dropout-sparsity`, `cell-type-imbalance`
- **Literature comparison**: *(Run `plk search BIO-P01` after ingesting cards)*
- **Status**: open

### BIO-P02 Accuracy drop on orphan proteins and multi-conformational binding pockets (open)
- **Symptom**: Structure/docking models excel on well-populated protein families yet degrade sharply when MSA depth < 30 or ligands induce pocket remodeling.
- **Mechanisms**: `msa-depth-sensitivity`, `docking-scoring-drift`, `wet-lab-validation`
- **Literature comparison**: *(Run `plk search BIO-P02`)*
- **Status**: open

### BIO-P03 Cross-cohort biomarker drift & inflated FDR in multi-omics classifiers (open)
- **Symptom**: Reported AUROC fails to replicate across external clinical cohorts due to center-specific sequencing artifacts and leakage.
- **Mechanisms**: `cross-cohort-generalization`, `false-discovery-rate`, `compute-scalability`
- **Literature comparison**: *(Run `plk search BIO-P03`)*
- **Status**: open
