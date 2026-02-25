# Letta + Obsidian Hook Contract

## Authority Model
- Obsidian files are canonical memory state.
- Letta memory blocks are advisory and can propose edits.
- Promotion from Letta to Obsidian requires citation gate pass.

## Hook Inputs
- Daily compaction event from `letta-sync-queue.ndjson`.
- Reliability deltas from `self-heal-log.ndjson`.
- Skill quality deltas from `skill-utility.ndjson`.

## Hook Outputs
- Curated notes in `/data/vault/brain/memory/curated/`.
- Optional Letta block updates for `shared_mission`, `shared_reliability`, and `general_ephemeral`.

## Promotion Gate
1. Critical claim has citation IDs.
2. Source tier meets threshold.
3. No contradictory trusted source in current window.
