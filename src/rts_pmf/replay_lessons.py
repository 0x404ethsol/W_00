from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class ReplayEvent:
    minute: float
    event_type: str
    value: float


@dataclass(frozen=True)
class Lesson:
    marker: str
    message: str
    severity: int


def replay_to_lessons(events: List[ReplayEvent]) -> List[Lesson]:
    lessons: List[Lesson] = []
    for event in events:
        mm = int(event.minute)
        ss = int((event.minute - mm) * 60)
        ts = f"{mm}:{ss:02d}"

        if event.event_type == "resource_float" and event.value > 1000:
            lessons.append(
                Lesson(
                    marker="resource_float",
                    message=f"You floated cash at {ts}; convert to units or tech sooner.",
                    severity=3,
                )
            )
        elif event.event_type == "missed_anti_air" and event.value >= 1:
            lessons.append(
                Lesson(
                    marker="missed_anti_air",
                    message=f"You missed anti-air reaction at {ts}; scout air timing and pre-position counters.",
                    severity=4,
                )
            )
        elif event.event_type == "idle_production" and event.value > 20:
            lessons.append(
                Lesson(
                    marker="idle_production",
                    message=f"Production was idle for {event.value:.0f}s at {ts}; queue during fights.",
                    severity=2,
                )
            )

    dedup: Dict[str, Lesson] = {}
    for lesson in lessons:
        current = dedup.get(lesson.marker)
        if current is None or lesson.severity > current.severity:
            dedup[lesson.marker] = lesson

    return sorted(dedup.values(), key=lambda x: x.severity, reverse=True)[:5]
