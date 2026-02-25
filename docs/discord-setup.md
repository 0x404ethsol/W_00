# Discord Operations Setup

## Category Layout (12)
1. `00-control-tower`
2. `01-incident-feed`
3. `02-upgrade-audit`
4. `03-swarm-stage-gates`
5. `04-cost-and-budget`
6. `05-model-routing`
7. `06-research-verification`
8. `07-execution-ops`
9. `08-skill-patches`
10. `09-memory-promotion`
11. `10-family-priority-lane`
12. `11-admin-private`

## Channel Rules
- Allowlist-only posting for bot actions.
- Disable bot role management and moderation writes by default.
- Route alert-only messages to `01-incident-feed`, `02-upgrade-audit`, and `04-cost-and-budget`.

## Required Alerts
- Upgrade canary failures.
- Swarm stage rollback triggers.
- Daily budget threshold > 85%.
- Citation gate failures on critical claims.

## Delivery Targets
- Use explicit `user:<id>` or `channel:<id>` targets only.
- Avoid bare IDs to prevent misrouting.
