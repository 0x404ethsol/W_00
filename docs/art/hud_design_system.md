# HUD Design System (Competitive Runtime)

## Goals
1. Command density with instant readability.
2. Clear separation between strategic info and tactical urgency.
3. Fast keyboard/mouse flow with minimal travel.

## Token Baseline
1. Spacing grid: 4/8/16/24/32/48/64.
2. Font hierarchy:
- Display/headers: `Orbitron`.
- Body/action labels: `Teko`.
3. Contrast floor:
- Body text >= 4.5:1.
- Key stats >= 7:1 target.

## Panel Grammar
1. Top bar: economy, score, synergy, spike timers.
2. Right command panel: build cards, power cards, replay controls.
3. Minimap: persistent with command issue support.
4. Status ticker: single authoritative high-priority feed.

## Interaction States
1. Every button has default/hover/focus/active/disabled.
2. Focus rings are mandatory for keyboard navigation.
3. Disabled states include reason text where user action is required.

## Alert Tiers
1. Tier A: base under attack, critical resource failure.
2. Tier B: objective contested, unit production blocked.
3. Tier C: informational updates (scouting, queue complete).

## Motion Policy
1. Utility motion only:
- panel transitions 150-220ms.
- warning pulse <= 900ms cycle.
2. Respect reduced-motion preference for non-essential animations.

