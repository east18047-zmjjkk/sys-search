# Domain Profile, Venue Tiers & Database Routing

## 1. Target Research Domains
- **临床医学 (Clinical Medicine)**
- **流行病学 (Epidemiology)**
- **生物信息学 (Bioinformatics & Computational Biology)**
- **医学 AI 交叉 (Medical AI / Biomedical Informatics)**

## 2. Database Routing & Query Syntax Mapping

| Target Source | Primary Execution Tool / Skill | Coverage & Notes |
| :--- | :--- | :--- |
| **PubMed** | `pubmed-database` (+ `literature-search-europepmc`) | Biomedical literature, MeSH terms, `[Title/Abstract]`, `("YYYY/MM/DD"[PDAT] : "YYYY/MM/DD"[PDAT])`, `English[lang]` |
| **arXiv** | `literature-search-arxiv` | AI, ML, CV, NLP, Quantitative Biology (`cs.CV`, `cs.LG`, `cs.CL`, `cs.AI`, `q-bio.*`). Retain as `Preprint`. |
| **bioRxiv** | `literature-search-biorxiv` (narrow window) + `literature-search-openalex` (source filter for bioRxiv across 6 years) | Use OpenAlex `primary_location.source.id` or venue filter when scanning multi-year bioRxiv to avoid API timeouts. Retain as `Preprint`. |
| **IEEE / ACM** | `literature-search-openalex` (filtered by IEEE/ACM publishers or target venues) + `search_web` | Covers IEEE TMI, JBHI, TPAMI, ACM KDD/BCB/CHI/CHIL with clean DOIs, citation counts, and OA links. |
| **Google Scholar** | `search_web` (targeted queries with `site:scholar.google.com` or publisher/conference queries) | Supplemental check for recent conference abstracts, clinical guidelines, and grey literature not yet indexed in PubMed/OpenAlex. |

## 3. High-Tier Venue Reference List (`T1-Top`)

Used by `dedup_merge.py` and the screening agent to flag top-tier venues (case-insensitive substring/normalized matching).

### Clinical Medicine & Epidemiology
- *The New England Journal of Medicine* (`NEJM`, `N Engl J Med`)
- *The Lancet*, *The Lancet Digital Health*, *The Lancet Oncology*, *The Lancet Neurology*, *The Lancet Public Health*
- *JAMA*, *JAMA Internal Medicine*, *JAMA Oncology*, *JAMA Network Open*, *JAMA Cardiology*
- *BMJ*
- *Nature Medicine*
- *Annals of Internal Medicine*
- *Circulation*, *European Heart Journal*
- *International Journal of Epidemiology*, *American Journal of Epidemiology*, *Epidemiology*, *European Journal of Epidemiology*
- *PLOS Medicine*

### Bioinformatics & Computational Biology
- *Nature*, *Science*, *Cell*
- *Nature Methods*, *Nature Biotechnology*, *Nature Genetics*, *Nature Computational Science*, *Nature Communications*, *Science Advances*, *Cell Systems*, *Cell Genomics*
- *Genome Biology*, *Genome Research*, *Nucleic Acids Research*
- *Bioinformatics*, *Briefings in Bioinformatics*, *PLOS Computational Biology*, *GigaScience*, *BMC Bioinformatics*

### Medical AI, Imaging & Biomedical Informatics
- **Journals**: *npj Digital Medicine*, *Nature Biomedical Engineering*, *Medical Image Analysis*, *IEEE Transactions on Medical Imaging* (`IEEE TMI`), *IEEE Journal of Biomedical and Health Informatics* (`IEEE JBHI`), *IEEE Transactions on Pattern Analysis and Machine Intelligence* (`IEEE TPAMI`), *Journal of the American Medical Informatics Association* (`JAMIA`), *Journal of Biomedical Informatics*, *Artificial Intelligence in Medicine*, *Radiology*, *Radiology: Artificial Intelligence*
- **Conferences**: `MICCAI`, `IPMI`, `MIDL`, `NeurIPS`, `ICML`, `ICLR`, `CVPR`, `ICCV`, `ECCV`, `AAAI`, `ACL`, `EMNLP`, `KDD`, `ACM CHIL`, `MLHC`, `AMIA`

## 4. Conceptual Framework & Cutoff Rationale Guide

### Framework A: PICOS (Clinical Medicine & Epidemiology)
- **P (Population / Patient)**: 疾病定义、诊断标准（如 ICD-10/WHO 标准）、年龄/人群切点及依据。
- **I (Intervention / Exposure)**: 干预措施、暴露因素或待评估 AI/生信模型，明确阈值/定义依据。
- **C (Comparator)**: 对照组（标准诊疗、传统统计模型、基线算法等）。
- **O (Outcome)**: 主要/次要结局指标（如 OS/PFS、AUROC/AUPRC、C-index、Calibration、临床净获益 DCA）及随访时间切点依据。
- **S (Study Design)**: RCT、前瞻性/回顾性队列、病例对照、诊断试验、多中心外部验证等。

### Framework B: Population/Object × Method × Outcome (Bioinformatics & Medical AI)
- **研究对象 (Population / Modality / Omics)**: 如多组学数据、电子病历 EHR、医学影像（CT/MRI/WSI）、真实世界队列。
- **核心方法 (Method / Technical Route)**: 如 Foundation Model、GNN、Survival Analysis、Causal Inference、Federated Learning。
- **评估目标与结局 (Task & Outcome)**: 疾病诊断、预后预测、靶点发现、可解释性、外部泛化性。

> **Rule**: Every conceptual facet MUST include an explicit `定义与切点依据` (Operational Definition & Cutoff Rationale) row in `search_log.md`.
