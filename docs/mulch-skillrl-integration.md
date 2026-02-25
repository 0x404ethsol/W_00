# Mulch SkillRL Integration

## Goal
Use runtime telemetry to generate, validate, and promote skill patches safely.

## Signal Sources
- `self-heal-log.ndjson`
- `ensemble-ledger.ndjson`
- `swarm-ledger.ndjson`
- `skill-utility.ndjson`
- `route-eval.ndjson`

## Loop
1. Extract recurring failure motifs.
2. Propose patch candidate with reproducible evidence.
3. Canary on one general lane.
4. Promote only when pass-rate and reliability gates meet policy.

## Promotion Gates
- Canary pass rate >= 0.90
- No Sev2+ incident during canary window
- No budget overrun caused by patch
- Citation gate still enforced for critical outputs

## Rollback Gates
- Error-rate surge above baseline +10%
- P95 latency regression above policy threshold
- Token-spend per success worsens for 2 consecutive windows
