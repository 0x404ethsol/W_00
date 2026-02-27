#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Dict

PLACEHOLDER = re.compile(r"\$\{([A-Z0-9_]+)\}")


def substitute_env(raw: str) -> str:
    def repl(match: re.Match[str]) -> str:
        key = match.group(1)
        value = os.environ.get(key)
        if value is None:
            return match.group(0)
        return value

    return PLACEHOLDER.sub(repl, raw)


def unresolved_placeholders(raw: str) -> list[str]:
    found = set(PLACEHOLDER.findall(raw))
    return sorted(found)


def validate_policy(config: Dict[str, object]) -> list[str]:
    issues: list[str] = []
    agents = config.get("agents", {})
    defaults = agents.get("defaults", {}) if isinstance(agents, dict) else {}
    model = defaults.get("model", {}) if isinstance(defaults, dict) else {}
    subagents = defaults.get("subagents", {}) if isinstance(defaults, dict) else {}
    primary = str(model.get("primary", "")).lower() if isinstance(model, dict) else ""
    fallbacks = model.get("fallbacks", []) if isinstance(model, dict) else []

    candidates = [primary] + [str(item).lower() for item in (fallbacks if isinstance(fallbacks, list) else [])]
    for item in candidates:
        if "gemini-1.5" in item or "gemini 1.5" in item:
            issues.append("gemini_1_5_route_detected")

    if isinstance(subagents, dict):
        max_concurrent = int(subagents.get("maxConcurrent", 0) or 0)
        max_spawn_depth = int(subagents.get("maxSpawnDepth", 0) or 0)
        if max_concurrent > 30:
            issues.append("subagent_concurrency_exceeds_reliability_cap")
        if max_spawn_depth > 2:
            issues.append("subagent_spawn_depth_exceeds_reliability_cap")

    gateway = config.get("gateway", {})
    if isinstance(gateway, dict):
        bind = str(gateway.get("bind", "loopback")).strip().lower()
        if bind != "loopback":
            issues.append("gateway_bind_not_loopback")

    return issues


def main() -> None:
    parser = argparse.ArgumentParser(description="Render OpenClaw config template with environment variables.")
    parser.add_argument(
        "--template",
        default="/Users/0x404/Documents/Woo/runtime/templates/openclaw-config.template.json",
        help="Input template path.",
    )
    parser.add_argument(
        "--output",
        default="/Users/0x404/Documents/Woo/runtime/templates/openclaw-config.rendered.json",
        help="Rendered output path.",
    )
    parser.add_argument(
        "--allow-unresolved",
        action="store_true",
        help="Allow unresolved ${VAR} placeholders.",
    )
    args = parser.parse_args()

    template_path = Path(args.template)
    output_path = Path(args.output)

    raw = template_path.read_text(encoding="utf-8")
    rendered = substitute_env(raw)
    unresolved = unresolved_placeholders(rendered)

    if unresolved and not args.allow_unresolved:
        raise SystemExit(f"Unresolved placeholders: {', '.join(unresolved)}")

    config = json.loads(rendered)
    issues = validate_policy(config)
    if issues:
        raise SystemExit("Policy validation failed: " + ", ".join(issues))

    output_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "output": str(output_path), "unresolved": unresolved}, indent=2))


if __name__ == "__main__":
    main()
