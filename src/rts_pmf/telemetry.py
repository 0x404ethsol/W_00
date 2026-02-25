from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from pathlib import Path
from time import time
from typing import Dict, List


TELEMETRY_EVENT_TAXONOMY: Dict[str, List[str]] = {
    "landing": [
        "landing.view",
        "landing.cta_click",
        "landing.scroll_depth",
    ],
    "onboarding": [
        "onboarding.start",
        "onboarding.step_complete",
        "onboarding.skirmish_complete",
    ],
    "art_pipeline": [
        "art_pipeline.submit",
        "art_pipeline.accepted",
        "art_pipeline.rejected",
    ],
    "power": [
        "power.cast",
        "power.hit",
        "power.countered",
    ],
    "map": [
        "map.context",
    ],
}


@dataclass(frozen=True)
class TelemetryEvent:
    event_type: str
    player_id: str
    mode: str
    payload: Dict[str, object]
    ts_unix: float


class TelemetryStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def ingest(self, events: List[TelemetryEvent]) -> int:
        lines = [json.dumps({
            "eventType": e.event_type,
            "playerId": e.player_id,
            "mode": e.mode,
            "payload": e.payload,
            "tsUnix": e.ts_unix,
        }, separators=(",", ":")) for e in events]

        with self._lock:
            with self.path.open("a", encoding="utf-8") as f:
                for line in lines:
                    f.write(line + "\n")
        return len(lines)

    def stats(self) -> Dict[str, object]:
        if not self.path.exists():
            return {"total": 0, "byEventType": {}, "byFamily": {}, "taxonomy": TELEMETRY_EVENT_TAXONOMY}

        by_type: Dict[str, int] = {}
        by_family: Dict[str, int] = {}
        total = 0
        with self.path.open("r", encoding="utf-8") as f:
            for raw in f:
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    item = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                event_type = str(item.get("eventType", "unknown"))
                by_type[event_type] = by_type.get(event_type, 0) + 1
                family = _event_family(event_type)
                by_family[family] = by_family.get(family, 0) + 1
                total += 1

        return {
            "total": total,
            "byEventType": by_type,
            "byFamily": by_family,
            "taxonomy": TELEMETRY_EVENT_TAXONOMY,
            "path": str(self.path),
        }


def _event_family(event_type: str) -> str:
    if "." in event_type:
        prefix = event_type.split(".", 1)[0]
        if prefix in TELEMETRY_EVENT_TAXONOMY:
            return prefix
    return "core"


def event_from_payload(payload: Dict[str, object]) -> TelemetryEvent:
    return TelemetryEvent(
        event_type=str(payload.get("eventType", "unknown")),
        player_id=str(payload.get("playerId", "anon")),
        mode=str(payload.get("mode", "unknown")),
        payload=dict(payload.get("payload", {})),
        ts_unix=float(payload.get("tsUnix", time())),
    )
