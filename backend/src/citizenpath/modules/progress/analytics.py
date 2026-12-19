"""Descriptive measures over one learner's ordered evidence window."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from .public import Curriculum, Observation, Outcome

type Row = dict[str, object]


@dataclass(frozen=True)
class Policy:
    minimum: int
    low: int
    strong: int
    gain: int


@dataclass(frozen=True)
class Window:
    zone: ZoneInfo
    first: date
    last: date

    def bounds(self) -> tuple[datetime, datetime]:
        def midnight(d: date) -> datetime:
            return datetime.combine(d, time.min, self.zone).astimezone(UTC)

        return midnight(self.first), midnight(self.last + timedelta(days=1))


def percent(n: int, total: int) -> float | None:
    return round(n * 100 / total, 2) if total else None


def performance(values: list[bool], p: Policy) -> Row:
    n = len(values)
    correct = sum(values)
    status = "insufficient_evidence"
    delta = None
    if n >= p.minimum:
        half = n // 2
        older = sum(values[:half]) * 100 / half
        recent = sum(values[-half:]) * 100 / half
        delta = round(recent - older, 2)
        if min(older, recent) >= p.strong:
            status = "consistently_strong"
        elif recent - older >= p.gain:
            status = "improving"
        elif correct * 100 < n * p.low:
            status = "low_observed_accuracy"
        else:
            status = "mixed"
    return dict(
        count=n,
        correct=correct,
        accuracy=percent(correct, n),
        classification=status,
        change_points=delta,
    )


def streaks(days: set[date], end: date) -> Row:
    run = best = current = 0
    previous = None
    for day in sorted(days):
        run = run + 1 if previous and (day - previous).days == 1 else 1
        best = max(best, run)
        previous = day
    if previous and (end - previous).days <= 1:
        current = run
    return dict(current=current, longest=best, active_days=len(days))


def summary(events: list[Observation], policy: Policy) -> Row:
    row: Row = {}
    for source in ("practice", "mock"):
        row[source] = performance(
            [e.correct for e in events if e.evidence == source and e.correct is not None], policy
        )
    row["lesson_events"] = sum(e.evidence == "lesson" for e in events)
    return row


@dataclass
class Report:
    events: list[Observation]
    outcomes: list[Outcome]
    window: Window
    policy: Policy

    def overall(self, tree: Curriculum) -> Row:
        passed = sum(o.passed for o in self.outcomes)
        count = len(self.outcomes)
        done = {e.revision for e in self.events if e.evidence == "lesson"}
        completed = len(done.intersection(tree.lessons))
        return dict(
            summary(self.events, self.policy),
            lessons=dict(
                completed=completed,
                total=len(tree.lessons),
                percent=percent(completed, len(tree.lessons)),
            ),
            examinations=dict(
                completed=count,
                passed=passed,
                pass_rate=percent(passed, count),
                average_percentage=round(sum(o.percentage for o in self.outcomes) / count, 2)
                if count
                else None,
            ),
        )

    def calendar(self, weekly: bool = False) -> list[Row]:
        groups: dict[date, list[Observation]] = defaultdict(list)
        for e in self.events:
            day = e.occurred_at.astimezone(self.window.zone).date()
            start = day - timedelta(days=day.weekday()) if weekly else day
            groups[start].append(e)
        return [
            dict(summary(groups[day], self.policy), start=day, activity=len(groups[day]))
            for day in sorted(groups, reverse=True)
        ]

    def streaks(self) -> Row:
        return streaks(
            {e.occurred_at.astimezone(self.window.zone).date() for e in self.events},
            self.window.last,
        )

    def areas(self, tree: Curriculum, level: str) -> list[Row]:
        active = {"chapters": tree.chapters, "topics": tree.topics, "concepts": tree.concepts}[
            level
        ]
        grouped: dict[str, list[Observation]] = defaultdict(list)
        available: dict[str, set[UUID]] = defaultdict(set)
        completed: set[UUID] = set()
        for rid, (topic, chapter, concepts) in tree.lessons.items():
            for key in {"chapters": {chapter}, "topics": {topic}, "concepts": concepts}[level]:
                available[key].add(rid)
        for event in self.events:
            if event.evidence == "lesson":
                completed.add(event.revision)
                continue
            if level == "concepts":
                targets = {c.key for c in event.concepts}
            else:
                index = 1 if level == "chapters" else 0
                targets = {tree.paths[c][index] for c in event.concepts if c in tree.paths}
            for key in targets:
                grouped[key].append(event)
        rows = []
        for key in sorted(active | grouped.keys()):
            row = summary(grouped[key], self.policy)
            del row["lesson_events"]
            done = len(available[key] & completed)
            total = len(available[key])
            row.update(
                key=key,
                current=key in active,
                lessons=dict(completed=done, total=total, percent=percent(done, total)),
            )
            rows.append(row)
        return rows

    def readiness(self, tree: Curriculum) -> Row:
        practice = [e for e in self.events if e.evidence == "practice"]
        accuracy = percent(sum(e.correct is True for e in practice), len(practice))
        covered = {tree.paths[c][0] for e in practice for c in e.concepts if c in tree.paths}
        topics = len(tree.topics & covered)
        coverage = percent(topics, len(tree.topics))
        recent = self.outcomes[-3:]
        passes = sum(o.passed for o in recent)
        reasons = []
        if len(practice) < 20:
            reasons.append("need_20_practice_answers")
        if len(recent) < 3:
            reasons.append("need_3_completed_mocks")
        if not tree.topics:
            reasons.append("no_current_topics")
        if reasons:
            status = "insufficient_evidence"
        else:
            if sum(e.correct is True for e in practice) * 100 < self.policy.strong * len(practice):
                reasons.append("practice_below_target")
            if passes < 2:
                reasons.append("fewer_than_two_recent_passes")
            if topics * 100 < 60 * len(tree.topics):
                reasons.append("topic_coverage_below_target")
            status = "needs_practice" if reasons else "meets_study_targets"
        return dict(
            status=status,
            reasons=reasons or ["all_study_targets_met"],
            practice_count=len(practice),
            practice_accuracy=accuracy,
            recent_mocks=len(recent),
            recent_passes=passes,
            topics_covered=topics,
            topics_total=len(tree.topics),
            coverage=coverage,
            practice_target=self.policy.strong,
            coverage_target=60,
            required_recent_passes=2,
            interpretation="study_heuristic_only",
        )

    def weak_areas(self, tree: Curriculum) -> list[Row]:
        groups: dict[str, list[Observation]] = {key: [] for key in tree.concepts}
        for e in self.events:
            if e.evidence != "lesson":
                for key in {c.key for c in e.concepts}:
                    groups.setdefault(key, []).append(e)
        rows = []
        for key, events in groups.items():
            for source in ("practice", "mock"):
                values = [
                    e.correct for e in events if e.evidence == source and e.correct is not None
                ]
                rows.append(
                    dict(
                        performance(values, self.policy),
                        key=key,
                        source=source,
                        current=key in tree.concepts,
                    )
                )
        priority = [
            "low_observed_accuracy",
            "improving",
            "mixed",
            "insufficient_evidence",
            "consistently_strong",
        ]
        return sorted(
            rows,
            key=lambda r: (
                priority.index(str(r["classification"])),
                str(r["key"]),
                str(r["source"]),
            ),
        )
