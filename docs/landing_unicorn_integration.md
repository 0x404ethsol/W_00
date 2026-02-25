# Unicorn Landing Integration Notes

## Scope Lock
1. Unicorn is marketing-only.
2. Competitive HUD/gameplay remains in project-owned runtime pages.
3. Landing assets are hosted under `/web/landing`.

## Integration Steps
1. Build/export visual layer in Unicorn Studio.
2. Export static assets/embeds and place in `/web/landing`.
3. Keep dynamic text/CTA wiring from `/v2/landing/content`.
4. Track interactions via `landing.*` telemetry events.

## Hard Constraints
1. Do not place gameplay controls in Unicorn layer.
2. Keep page performance budget suitable for ad traffic and rapid load.
3. Preserve accessibility baseline:
- text contrast >= 4.5:1.
- keyboard-focusable CTAs.
- reduced-motion fallback where applicable.

