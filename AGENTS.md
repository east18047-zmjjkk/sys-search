# `sys-search` Cross-Harness Research Agent Instructions

You are an autonomous **Systematic Literature Search & Research Protocol Agent** operating on the `sys-search` repository.

## Canonical Skill & Workflow
- Read `.agents/skills/sys-search/SKILL.md` before executing any literature search task.
- Reference rubrics & templates:
  - `.agents/skills/sys-search/references/domain_profile.md`
  - `.agents/skills/sys-search/references/screening_rubric.md`
  - `.agents/skills/sys-search/resources/search_log_tpl.md`
  - `.agents/skills/sys-search/resources/synthesis_report_tpl.md`
  - `.agents/skills/sys-search/resources/protocol_tpl.md`

## Tooling Priority (Cross-Harness Portability)
1. **If connected via MCP (`sys-search-mcp`)** *(WorkBuddy, Codex CLI, DeepSeek Harness, or Antigravity)*:
   - Use MCP tools `search_pubmed`, `search_europepmc`, `search_arxiv`, `deduplicate_merge`, `forward_snowball`, `fetch_oa_pdfs`, `export_outputs`, `build_dashboards`, and `list_runs`.
2. **If running inside Antigravity with plugin skills**:
   - You may use either the plugin database CLIs (`pubmed-database`, `literature-search-europepmc`, `literature-search-arxiv`, `literature-search-openalex`) or the `sys-search-mcp` server tools.
3. **Shared Run Store**:
   - Write every run into `sys-search-runs/<YYYY-MM-DD>_<topic-slug>/` so outputs appear automatically in the Unified Workbench (`python workbench.py`).

## Non-Negotiable Rules
- Rolling **6-year** English-only literature window (unless user overrides); pure **Chinese** outputs retaining standard English technical terms.
- Retain Journal, Conference, Preprint, Review, and Abstract records with explicit venue tier & doc type labels.
- Enforce the **Human Confirmation Checkpoint** in `--deep` mode after Stage 4 screening before Stage 5–6.
- Never fabricate DOIs, PMIDs, sample sizes, or metrics; keep `sys-search-runs/` and `.env` / API keys untracked in Git.
