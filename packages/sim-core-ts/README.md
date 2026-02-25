# sim-core-ts

Shared deterministic simulation primitives for browser client + realtime gateway.

## Design Targets

- 30Hz fixed tick
- turn-based lockstep compatibility (`turnMs=100`, `commandDelayTurns=2`)
- deterministic RNG per match seed
- fixed-point math for combat/economy critical paths
- stable state hash snapshots every 30 ticks

## Current Structure

- `src/types.ts`: runtime command and snapshot contracts
- `src/fixed.ts`: fixed-point helpers
- `src/rng.ts`: deterministic PRNG
- `src/reducer.ts`: deterministic turn ordering + minimal reducer
- `src/hash.ts`: stable state hash builder
- `src/index.ts`: package exports
