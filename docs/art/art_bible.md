# RTS Art Bible (Stylized Military Realism)

## Mission
Ship readable, high-impact visuals that preserve classic RTS clarity while feeling modern and premium.

## Faction Palette Contracts

1. `iron_republic`
- Primary: brass steel, warm armor trim, industrial olive.
- Accent: amber command lights.
- Readability target: heavy profile, clear tank silhouettes.

2. `dust_raiders`
- Primary: sand bronze, oxidized metal, dust canvas.
- Accent: hazard orange.
- Readability target: fast, angled silhouettes and lighter armor masses.

3. `midnight_foundry`
- Primary: carbon black, molten copper, heat bloom edges.
- Accent: red-orange laser cores.
- Readability target: compact aggressive forms with visible heat signatures.

4. `glacial_front`
- Primary: glacial blue-gray, titanium, frost white panels.
- Accent: cyan comms strips.
- Readability target: longer range silhouettes, disciplined geometry.

## Silhouette Rules

1. Unit class must be identifiable at standard RTS zoom in under 500ms.
2. Combat units keep stable proportions across skins.
3. No skin may alter hitbox readability class.
4. Hero/general VFX cannot obscure projectile readability.

## Material Language

1. PBR baseline with restrained roughness ranges by faction.
2. Normal map intensity cap to avoid muddy distance readability.
3. Metallic highlights only on gameplay-relevant edges and faction marks.

## VFX Readability

1. Explosions:
- Center flash <= 120ms.
- Smoke decay staged to preserve battlefield legibility.

2. Weapon impact:
- Distinct color families per damage archetype (kinetic, laser, incendiary, EMP).
- One major impact cue + one trailing cue only.

3. Overdraw budget:
- Max concurrent high-alpha full-screen particles limited by tiered quality profile.

