#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Dict, List


def _today_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def _read_ndjson(path: Path) -> List[Dict[str, object]]:
    if not path.exists():
        return []
    rows: List[Dict[str, object]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            raw = line.strip()
            if not raw:
                continue
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if isinstance(payload, dict):
                rows.append(payload)
    return rows


def _write_ndjson(path: Path, rows: List[Dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, separators=(",", ":")) + "\n")


def _safe_int(v: object, default: int = 0) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _safe_float(v: object, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _estimate_usd(route: str, tokens: int) -> float:
    cost_per_1k = {
        "cheap": 0.0015,
        "mid": 0.0030,
        "premium": 0.0080,
        "planning": 0.0100,
        "critical": 0.0200,
    }
    return (max(0, tokens) / 1000.0) * cost_per_1k.get(route, 0.0020)


def repair(base_path: Path, *, date: str | None = None) -> Dict[str, object]:
    target_date = date or _today_utc()
    decision_path = base_path / "decision-ledger.ndjson"
    budget_path = base_path / "budget-usage.ndjson"
    state_path = base_path / "autonomy-state.json"

    decisions = _read_ndjson(decision_path)
    seen_keys: set[str] = set()
    tokens_used = 0
    usd_estimate = 0.0
    blocked_tasks = 0

    for row in decisions:
        if str(row.get("date", "")).strip() != target_date:
            continue
        key = str(row.get("decision_key", "")).strip()
        if key and key in seen_keys:
            continue
        if key:
            seen_keys.add(key)

        status = str(row.get("status", "")).strip().lower()
        if status == "budget_blocked":
            blocked_tasks += 1
            continue

        tokens = _safe_int(row.get("actual_tokens", row.get("token_estimate", 0)), 0)
        tokens_used += max(0, tokens)
        route = str(row.get("route", "cheap")).strip().lower() or "cheap"
        usd_estimate += _estimate_usd(route, tokens)

    prior_budget_rows = _read_ndjson(budget_path)
    rewritten_rows = [r for r in prior_budget_rows if str(r.get("date", "")).strip() != target_date]
    rewritten_rows.append(
        {
            "ts_unix": dt.datetime.now(dt.timezone.utc).timestamp(),
            "date": target_date,
            "window": "daily",
            "tokens_used": tokens_used,
            "usd_estimate": round(usd_estimate, 6),
            "blocked_tasks": blocked_tasks,
            "degrade_mode": "normal",
            "repair_applied": True,
        }
    )
    _write_ndjson(budget_path, rewritten_rows)

    if state_path.exists():
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            state = {}
    else:
        state = {}

    state["tokens_spend_today"] = tokens_used
    state["budget_spend_today_usd"] = round(usd_estimate, 6)
    state_path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    return {
        "date": target_date,
        "tokens_used": tokens_used,
        "usd_estimate": round(usd_estimate, 6),
        "blocked_tasks": blocked_tasks,
        "decision_count": len(seen_keys),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Repair inflated budget snapshots from decision-ledger ground truth.")
    parser.add_argument("--base-path", default="/data/.openclaw/workspace-sentinel")
    parser.add_argument("--date", default="")
    args = parser.parse_args()
    result = repair(Path(args.base_path), date=str(args.date).strip() or None)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
