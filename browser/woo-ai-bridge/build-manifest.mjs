#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";

const projectRoot = process.cwd();
const manifestPath = path.join(projectRoot, "manifest.json");
const distDir = path.join(projectRoot, "dist");
const outManifestPath = path.join(distDir, "manifest.json");

function readJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

function collectTokens() {
  const tokens = [];
  const fileFromEnv = process.env.CHROME_TRIAL_TOKENS_FILE;
  if (fileFromEnv) {
    const resolved = path.isAbsolute(fileFromEnv) ? fileFromEnv : path.join(projectRoot, fileFromEnv);
    if (fs.existsSync(resolved)) {
      const parsed = readJson(resolved);
      if (Array.isArray(parsed)) {
        tokens.push(...parsed);
      } else if (Array.isArray(parsed.trial_tokens)) {
        tokens.push(...parsed.trial_tokens);
      }
    }
  }

  const envVars = [
    "CHROME_PROMPT_API_TRIAL_TOKEN",
    "CHROME_WRITER_API_TRIAL_TOKEN",
    "CHROME_REWRITER_API_TRIAL_TOKEN",
    "CHROME_PROOFREADER_API_TRIAL_TOKEN",
    "CHROME_WEBNN_TRIAL_TOKEN",
    "CHROME_WEBAPP_INSTALLATION_TRIAL_TOKEN"
  ];
  for (const key of envVars) {
    const v = process.env[key];
    if (typeof v === "string" && v.trim()) {
      tokens.push(v.trim());
    }
  }

  const uniq = [...new Set(tokens.filter(Boolean))];
  return uniq;
}

function copyAsset(fileName) {
  fs.copyFileSync(path.join(projectRoot, fileName), path.join(distDir, fileName));
}

function main() {
  if (!fs.existsSync(manifestPath)) {
    throw new Error(`Missing manifest: ${manifestPath}`);
  }

  const manifest = readJson(manifestPath);
  const tokens = collectTokens();
  manifest.trial_tokens = tokens;

  fs.mkdirSync(distDir, { recursive: true });
  fs.writeFileSync(outManifestPath, `${JSON.stringify(manifest, null, 2)}\n`, "utf8");

  for (const asset of ["service_worker.js", "bridge.js", "options.html", "options.js"]) {
    copyAsset(asset);
  }

  console.log(`Built extension manifest with ${tokens.length} trial token(s).`);
}

main();
