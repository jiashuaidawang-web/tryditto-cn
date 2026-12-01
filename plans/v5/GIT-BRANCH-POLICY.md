# V5 Git Branch Policy

## Protected

- Never delete historical research or V4 feature branches.
- Never force-push.
- Never discard uncommitted research without an explicit stop receipt.
- Never silently rewrite frozen research reports/datasets/conclusions.

## Branch roles

| Branch | Role |
| --- | --- |
| `research/*` | Research assets and experiments only |
| `feature/v5-engineering` | Main V5 engineering integration line (cut from `origin/master_agent_v4` @ `c101a04`) |
| `feature/v5-mXX-*` | Milestone/feature branches → PR into engineering |
| `master_agent_v5` | Future stable V5 baseline (create when M01+ stabilizes) |
| `master` / `master_agent_v3` / `master_agent_v4` | Historical baselines; do not mix large V5 onto research tip |

## Flow

1. Research stop commits stay on `research/r08-b-model-validation`.
2. Product/control-plane work lands on `feature/v5-engineering`.
3. Milestone work uses short-lived `feature/v5-mXX-*` branches.
4. Research continues only on `research/*`.

## Commit norms

- Prefer why over what.
- No secrets.
- Update `plans/v5/PROJECT-STATUS.md` after meaningful Build deliveries.
- Do not edit AGENTS.md frozen solver list.

## Rollback

Revert commits or PR reverts on engineering; do not rewrite research history to “undo” product mistakes.
