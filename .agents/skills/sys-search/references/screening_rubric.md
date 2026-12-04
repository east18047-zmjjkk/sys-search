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

## 3. Reading Priority Tiers (`priority_tier`: 核心必读 / 背景参考 / 备选 / 排除)

Every screened record MUST be assigned **both** a technical route tag (`#...`) and one of the four standardized reading-priority labels (`priority_tier`):

| `priority_tier` | 标签形式 | 判定标准 | 后续动作 |
| :--- | :--- | :--- | :--- |
| **`核心必读`** | `★ 核心必读` / `#核心必读` | 满足以下至少两项：① `T1-Top` 顶刊/顶会或高影响力基准；② 定义关键技术路线或公开验证数据集；③ 直接对标用户核心研究问题与统计设计；④ 适合作为 Forward 滚雪球锚点（建议每轮 5–15 篇） | 执行 **Forward 滚雪球**、OA 全文拉取、重点精读与深度对比矩阵 |
| **`背景参考`** | `#背景参考` | 直接支撑研究背景、机制假说、协变量/敏感性分析依据（如相关综述、配体机制、临床预后锚点、公共参考图谱综述），但不作为核心方法基准 | 纳入综述、Obsidian 卡片与 BibTeX/RIS，用于 Introduction/Discussion 引用 |
| **`备选`** | `#备选` | 与课题存在一定交叉或方法学补充价值（如相近疾病对照、工具方法或次要验证），当前轮次暂不优先精读，留作扩展储备 | 纳入 `extraction_matrix.csv`、Obsidian 卡片与 BibTeX/RIS 备查 |
| **`排除`** | `#排除` | 经标题/摘要或全文筛选不符合纳排标准 | 归档至 `excluded_papers.json` 及 `search_log.md`，附标准 `E1`–`E6` 中文排除理由 |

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
