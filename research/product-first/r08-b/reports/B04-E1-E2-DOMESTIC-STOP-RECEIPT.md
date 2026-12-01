# B04-E1/E2 Domestic Run — Stop Receipt

Date: 2026-12-01  
Branch: `research/r08-b-model-validation`  
Policy: Product First + Research Driven + Engineering Parallel (V5 Master Plan M00)

## Process status

- Checked for live `e1_e2_domestic` / `relationship_b04` processes: **none running**.
- Stale pid file: `research/product-first/r08-b/datasets/b04-e1-e2-domestic/full-run.pid` contained `61828` (absent).
- `full-run.log`: Hy4 Flash probe only.
- `full-run-continue.log`: listed 152 models; skipped Hy4 Flash (`CHECKPOINT`); probed Hy4 (D02) then stopped. No `models/hy4/` raw directory.

## Preserved assets (do not delete)

- Completed first-model report: Hy4 Flash run `b04-e1-e2-domestic-20261201T085423Z`
  - Exact match (REFERENCE_RULE_OVERLAP, denominator 48): E0 27 / E1 30 / E2 30
  - `publishesMatch=false`, `finalRecommendation=false`
- Reports: `B04-E1-E2-DOMESTIC-*.md` (including review book for hy4-flash)
- Executor/tests: `src/relationship_b04/e1_e2_domestic_execute.py`, `tests/test_e1_e2_domestic.py`
- Dataset tree under `datasets/b04-e1-e2-domestic/`

## Explicit non-claims

- No winner declared.
- Not independent human gold; not production acceptance.
- Provider identity remains `PROVIDER_DECLARED` / `BACKEND_UNVERIFIED`.
- Domestic family D02–D18 were **not** scored.

## Stop decision

Remaining domestic model E1/E2 (D02–D18), E3/E4, independent holdout, and formal B03 semantic acceptance move to **Research Backlog**. They are **not** a unified blocker for V5 product engineering.

Do **not** resume the domestic family run unless a new budget and research task are explicitly approved.
Do **not** silently rewrite historical conclusions in frozen reports.

## Next control plane

See `plans/v5/RESEARCH-BACKLOG.md` and `plans/v5/PROJECT-STATUS.md` after M00 plan files land.
