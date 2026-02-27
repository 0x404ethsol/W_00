#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import shutil
import subprocess
import time
from pathlib import Path
from typing import Iterable, List


def _ndjson_append(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, separators=(",", ":")) + "\n")


def _pick_cli() -> List[str]:
    if shutil.which("openclaw"):
        return ["openclaw"]
    if shutil.which("node") and Path("/app/openclaw.mjs").exists():
        return ["node", "/app/openclaw.mjs"]
    raise RuntimeError("openclaw_cli_missing")


def _skill_roots(vault_root: Path) -> List[Path]:
    candidates = [
        vault_root / "brain" / "skills",
        vault_root / "skills",
        Path("/data/vault/brain/skills"),
        Path("/home/node/vault/brain/skills"),
    ]
    out: List[Path] = []
    for item in candidates:
        if item.exists() and item.is_dir() and item not in out:
            out.append(item)
    return out


def _inventory_skills(vault_root: Path) -> List[str]:
    names: set[str] = set()
    for root in _skill_roots(vault_root):
        for child in root.iterdir():
            if not child.is_dir():
                continue
            if (child / "SKILL.md").exists():
                names.add(child.name)
    return sorted(names)


def _select(skills: List[str], general: str, count: int) -> List[str]:
    if not skills:
        return []
    count = max(1, min(count, 5, len(skills)))
    seed = int(hashlib.sha256(f"{general}:{time.strftime('%Y-%m-%d')}".encode("utf-8")).hexdigest()[:12], 16)
    rng = random.Random(seed)
    picked = list(skills)
    rng.shuffle(picked)
    return sorted(picked[:count])


def _extract_text(payload: dict) -> str:
    rows = (((payload.get("result") or {}).get("payloads")) or [])
    out: List[str] = []
    for row in rows:
        text = str((row or {}).get("text", "")).strip()
        if text:
            out.append(text)
    return "\n".join(out).strip()


def _score(text: str, failed: bool) -> tuple[float, bool]:
    if failed:
        return (0.1, True)
    lower = text.lower()
    if "429" in lower or "budget" in lower or "rate limit" in lower:
        return (0.2, True)
    if len(text) >= 220:
        return (0.9, False)
    if len(text) >= 80:
        return (0.75, False)
    if len(text) > 0:
        return (0.55, False)
    return (0.25, True)


def run_tick(
    *,
    general: str,
    base_path: Path,
    workspace_path: Path,
    vault_root: Path,
    timeout_seconds: int,
    skills_per_day: int,
) -> dict:
    cli = _pick_cli()
    skills = _inventory_skills(vault_root)
    chosen = _select(skills, general=general, count=skills_per_day)

    utility_log = base_path / "skill-utility.ndjson"
    patch_log = base_path / "skill-patch-candidates.ndjson"

    created = 0
    failures = 0

    for skill in chosen:
        task_id = f"{time.strftime('%Y%m%d')}-{general}-{skill}"
        prompt = (
            f"Skill mastery drill for general '{general}'. Use skill '{skill}' to produce: "
            "(1) 3 concrete actions for today, (2) 1 failure mode to avoid, "
            "(3) 1 measurable success signal. Keep <= 180 words."
        )

        started = time.perf_counter()
        cmd = [*cli, "agent", "--agent", "main", "--message", prompt, "--json", "--timeout", str(timeout_seconds)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        latency_ms = (time.perf_counter() - started) * 1000.0

        text = ""
        if proc.returncode == 0 and proc.stdout.strip():
            try:
                payload = json.loads(proc.stdout)
                text = _extract_text(payload)
            except json.JSONDecodeError:
                text = proc.stdout.strip()

        score, error_flag = _score(text=text, failed=proc.returncode != 0)
        patch_candidate = bool(error_flag or score < 0.5)

        row = {
            "task_id": task_id,
            "general": general,
            "skills_used": [skill],
            "outcome_score": round(score, 4),
            "latency_ms": round(latency_ms, 2),
            "error_flag": error_flag,
            "patch_candidate": patch_candidate,
            "ts_unix": time.time(),
        }
        _ndjson_append(utility_log, row)
        created += 1
        if error_flag:
            failures += 1

        if patch_candidate:
            _ndjson_append(
                patch_log,
                {
                    "task_id": task_id,
                    "general": general,
                    "skill": skill,
                    "reason": "execution_error_or_low_score",
                    "outcome_score": round(score, 4),
                    "ts_unix": time.time(),
                },
            )

    summary = {
        "ok": failures == 0,
        "general": general,
        "skills_inventory": len(skills),
        "skills_selected": chosen,
        "records_written": created,
        "failures": failures,
        "base_path": str(base_path),
        "workspace_path": str(workspace_path),
        "vault_root": str(vault_root),
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run one daily skill-mastery tick for a target general.")
    parser.add_argument("--general", required=True, help="General identifier (example: greed, reia, clone)")
    parser.add_argument(
        "--base-path",
        default="/data/.openclaw/workspace-sentinel",
        help="Path where skill-utility.ndjson is stored.",
    )
    parser.add_argument(
        "--workspace-path",
        default="/data/.openclaw/workspace",
        help="Workspace path (for parity/reporting).",
    )
    parser.add_argument(
        "--vault-root",
        default="/data/vault",
        help="Vault root where brain/skills are located.",
    )
    parser.add_argument("--timeout-seconds", type=int, default=120)
    parser.add_argument("--skills-per-day", type=int, default=3)
    args = parser.parse_args()

    summary = run_tick(
        general=str(args.general).strip().lower(),
        base_path=Path(args.base_path),
        workspace_path=Path(args.workspace_path),
        vault_root=Path(args.vault_root),
        timeout_seconds=max(20, int(args.timeout_seconds)),
        skills_per_day=max(1, min(5, int(args.skills_per_day))),
    )
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
