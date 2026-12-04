# Screening Rubric, Paradigm Tagging & PRISMA Exclusion Codes

## 1. Core Screening Dimensions (初筛与精筛关注点)

Evaluate every deduplicated record along three primary axes:

1. **研究类型 (Study Type)**
   - Clinical / Epi: RCT, prospective/retrospective cohort, case-control, multi-center external validation, systematic review/meta-analysis.
   - Bioinformatics / Medical AI: Methodological benchmark, multi-cohort validation, foundation model pretraining/adaptation, clinical deployment/reader study.
   - **Retention Policy**: Retain `Preprint` (arXiv/bioRxiv), `Review`, and `Conference Abstract` if directly relevant — label them explicitly rather than excluding solely by document type.
2. **样本量 / 数据集 (Sample Size / Dataset)**
   - Prefer adequately powered cohorts, multi-center / external validation sets, or well-recognized public benchmarks (e.g., UK Biobank, MIMIC-IV, TCGA, GTEx, BraTS, CheXpert).
   - Flag small-sample / single-center / no-external-validation studies in `limitations` rather than blindly discarding if methodologically novel.
3. **方法创新性 (Methodological Innovation)**
   - Prioritize novel architectures, causal/mechanistic insights, rigorous bias/confounding control, or reproducible open-source pipelines over incremental parameter-tuning papers.

## 2. Paradigm / Technical Route Tagging (研究流派与技术路线标签)

Assign 1–3 concise, reusable tags per included paper (English or mixed canonical terms with `#` prefix) so papers naturally cluster into technical routes in both `synthesis_report.md` and Obsidian cards.

Examples:
- `#Foundation-Model` / `#Clinical-LLM`
- `#Multimodal-Fusion`
- `#Causal-Inference` / `#Target-Trial-Emulation`
- `#Survival-Analysis`
- `#SingleCell-Omics` / `#Spatial-Transcriptomics`
- `#Graph-Neural-Network`
- `#Federated-Learning`
- `#External-Validation` / `#Reader-Study`

## 3. Core Must-Read Flag (`★ 核心必读`)

Mark a paper as `core_must_read: true` (`★ 核心必读`) when it satisfies **at least two** of the following:
- Published in a `T1-Top` venue or exceptionally high-impact preprint/benchmark.
- Defines a major technical route, landmark dataset, or methodological paradigm shift.
- Directly addresses the user's exact research question with strong external validation or large-scale cohort evidence.
- Ideal anchor for **Forward Snowballing** (追查施引文献).

Aim for **5–15** `★ 核心必读` papers in a typical `--deep` run so Forward Snowballing stays focused and high-signal.

## 4. Standardized PRISMA Exclusion Codes (纯中文排除理由)

Every excluded paper MUST be assigned one primary code + a brief Chinese justification:

| Code | 中文分类 | 使用说明 |
| :--- | :--- | :--- |
| `E1` | **研究对象/人群不符** | 目标疾病、人群、模态或物种超出既定概念分面/切点 |
| `E2` | **方法/干预不符** | 未使用目标技术路线，或仅为简单调用/无关工具 |
| `E3` | **结局/评估指标不符** | 未报告核心临床结局或关键定量性能指标 |
| `E4` | **信息不足/无实证数据** | 纯观点评论、勘误、撤稿或缺乏基本方法与结果描述 |
| `E5` | **重复发表/版本覆盖** | 预印本已有完全对应的正式顶刊版本（保留正式版并注明原预印本） |
| `E6` | **时间或语言超限** | 超出近 6 年窗口或非英文文献（通常由脚本自动归类） |
