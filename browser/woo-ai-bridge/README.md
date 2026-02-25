# Woo AI Bridge (Chrome Extension)

## Build

1. Create local secret tokens file:
   - `./install-trial-tokens.sh`
2. Build extension manifest and assets:
   - `CHROME_TRIAL_TOKENS_FILE=./.secrets/trial-tokens.json node ./build-manifest.mjs`
3. Load unpacked extension from `dist/`.

## Token expiry check

- `CHROME_TRIAL_TOKENS_FILE=./.secrets/trial-tokens.json node ./check-trial-expiry.mjs`

Exit code is `2` if one or more tokens are expiring soon (21-day warning).

## Security

- Never commit real trial tokens.
- Keep `.secrets/` local-only.
- Keep `trial_tokens` out of source manifest until build-time injection.
