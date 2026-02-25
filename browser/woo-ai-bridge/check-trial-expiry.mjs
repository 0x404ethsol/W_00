#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";

function decodePayload(token) {
  const raw = String(token || "").trim();
  if (!raw) return null;

  for (let i = 0; i < raw.length; i += 1) {
    const ch = raw[i];
    if (ch === "{" || ch === "[") {
      try {
        return JSON.parse(raw.slice(i));
      } catch {
        break;
      }
    }
  }

  for (let i = 0; i < raw.length; i += 1) {
    const piece = raw.slice(i);
    try {
      const decoded = Buffer.from(piece, "base64").toString("utf8");
      const start = decoded.indexOf("{");
      if (start >= 0) {
        return JSON.parse(decoded.slice(start));
      }
    } catch {
      continue;
    }
  }

  return null;
}

function main() {
  const cwd = process.cwd();
  const tokenFile = process.env.CHROME_TRIAL_TOKENS_FILE || path.join(cwd, ".secrets", "trial-tokens.json");
  if (!fs.existsSync(tokenFile)) {
    console.error(`Missing token file: ${tokenFile}`);
    process.exit(1);
  }

  const parsed = JSON.parse(fs.readFileSync(tokenFile, "utf8"));
  const tokens = Array.isArray(parsed) ? parsed : parsed.trial_tokens;
  if (!Array.isArray(tokens) || tokens.length === 0) {
    console.error("No trial tokens found.");
    process.exit(1);
  }

  const nowSec = Math.floor(Date.now() / 1000);
  const warnDays = 21;
  const warnSec = warnDays * 24 * 60 * 60;

  let hasExpiring = false;
  for (const token of tokens) {
    const payload = decodePayload(token);
    if (!payload || typeof payload.expiry !== "number") {
      console.log("Token: unable to decode expiry");
      continue;
    }

    const secondsLeft = payload.expiry - nowSec;
    const daysLeft = Math.floor(secondsLeft / (24 * 60 * 60));
    const feature = payload.feature || "unknown_feature";

    if (secondsLeft <= warnSec) {
      hasExpiring = true;
      console.log(`EXPIRING_SOON ${feature} in ${daysLeft} day(s)`);
    } else {
      console.log(`OK ${feature} expires in ${daysLeft} day(s)`);
    }
  }

  if (hasExpiring) {
    process.exitCode = 2;
  }
}

main();
