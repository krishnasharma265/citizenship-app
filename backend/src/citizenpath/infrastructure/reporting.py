"""Bounded SQL projections over feature-owned stores, without loading learner histories."""

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import Date, cast, func, or_, select, union_all

from citizenpath.modules.administration.management import Data
from citizenpath.modules.administration.models import Identity, ImportEvent, Release
from citizenpath.modules.administration.persistence import Catalog, visible
from citizenpath.modules.authentication.models import Credential
from citizenpath.modules.examinations.models import ExamRow
from citizenpath.modules.progress.models import Evidence
from citizenpath.modules.questions.models import PracticeSession
from citizenpath.modules.users.persistence import Account


def day(column: Any) -> Any:
    return cast(func.timezone("UTC", column), Date)


def rate(n: int, d: int) -> float | None:
    return round(100 * n / d, 1) if d else None


def cohort(value: int | float | None, size: int) -> int | float | str | None:
    return "suppressed" if 0 < size < 5 else value


async def dashboard(c: Catalog, days: int, now: datetime) -> Data:
    db = c.db
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    start = midnight - timedelta(days=days - 1)
    month = midnight - timedelta(days=29)
    total, verified, unknown = (
        await db.execute(
            select(
                func.count(),
                func.count(Credential.verified_at),
                func.count().filter(Account.registered_at.is_(None)),
            )
            .select_from(Account)
            .join(Credential)
        )
    ).one()
    registration_day = day(Account.registered_at)
    growth = {
        d: n
        for d, n in await db.execute(
            select(registration_day, func.count())
            .where(Account.registered_at >= start, Account.registered_at < now)
            .group_by(registration_day)
        )
    }
    learners = Credential.role == "learner"
    activity = Evidence.occurred_at >= start
    dau, mau, active, events, lessons, students = (
        await db.execute(
            select(
                func.count(Evidence.learner.distinct()).filter(Evidence.occurred_at >= midnight),
                func.count(Evidence.learner.distinct()).filter(Evidence.occurred_at >= month),
                func.count(Evidence.learner.distinct()).filter(activity),
                func.count().filter(activity),
                func.count().filter(activity & (Evidence.evidence == "lesson")),
                func.count(Evidence.learner.distinct()).filter(
                    activity & (Evidence.evidence == "lesson")
                ),
            )
            .select_from(Evidence)
            .join(Credential, Credential.user_id == Evidence.learner)
            .where(learners, Evidence.occurred_at >= min(month, start), Evidence.occurred_at < now)
        )
    ).one()
    # Mature cohorts end eight UTC dates before today. Use distinct accounts.
    returning = (
        select(Evidence.id)
        .where(
            Evidence.learner == Account.id,
            day(Evidence.occurred_at) == day(Account.registered_at) + 7,
            Evidence.occurred_at >= midnight - timedelta(days=days),
            Evidence.occurred_at < midnight,
        )
        .exists()
    )
    eligible, retained = (
        await db.execute(
            select(func.count(), func.count().filter(returning))
            .select_from(Account)
            .join(Credential)
            .where(
                learners,
                Account.registered_at >= midnight - timedelta(days=days + 7),
                Account.registered_at < midnight - timedelta(days=7),
            )
        )
    ).one()
    p = PracticeSession
    attempts, done, practicing = (
        await db.execute(
            select(
                func.count(),
                func.count().filter(p.completed < now),
                func.count(p.learner.distinct()),
            )
            .select_from(p)
            .join(Credential, Credential.user_id == p.learner)
            .where(learners, p.started >= start, p.started < now)
        )
    ).one()
    e = ExamRow
    scored = (e.state == "COMPLETED") & (e.finalized < now)
    exams, finished, passed, takers, graded = (
        await db.execute(
            select(
                func.count(),
                func.count().filter(scored),
                func.count().filter(scored & e.result["passed"].as_boolean()),
                func.count(e.learner.distinct()),
                func.count(e.learner.distinct()).filter(scored),
            )
            .select_from(e)
            .join(Credential, Credential.user_id == e.learner)
            .where(learners, e.started >= start, e.started < now)
        )
    ).one()
    metrics: Data = dict(
        accounts=total,
        verified_accounts=verified,
        unknown_registration_dates=unknown,
        new_registrations=sum(growth.values()),
        daily_active=cohort(dau, dau),
        monthly_active=cohort(mau, mau),
        active_learners=cohort(active, active),
        learning_events=cohort(events, active),
        lesson_completions=cohort(lessons, students),
        day_7_cohort=cohort(eligible, eligible),
        day_7_retention_pct=cohort(rate(retained, eligible), eligible),
        practice_started=cohort(attempts, practicing),
        practice_completed=cohort(done, practicing),
        practice_completion_pct=cohort(rate(done, attempts), practicing),
        mock_started=cohort(exams, takers),
        mock_completed=cohort(finished, takers),
        mock_completion_pct=cohort(rate(finished, exams), takers),
        mock_pass_pct=cohort(rate(passed, finished), graded),
    )
    trend = [
        dict(date=d.isoformat(), registrations=growth.get(d, 0))
        for d in (start.date() + timedelta(days=i) for i in range(days))
    ]
    inventory: Data = dict(chapters=0, topics=0, lessons=0, practice_questions=0, mock_questions=0)
    for kind, pool, n in await db.execute(
        select(Identity.kind, Identity.pool, func.count())
        .select_from(Release)
        .join(Identity)
        .where(
            visible(now.date(), testing=c.testing),
            Identity.kind.in_(("chapter", "topic", "lesson", "question")),
        )
        .group_by(Identity.kind, Identity.pool)
    ):
        inventory[pool + "_questions" if pool else kind + "s"] = n
    inventory["bilingual_records"] = sum(inventory.values())
    backlog: Data = dict(in_review=0, approved=0, rejected=0, withdrawn=0)
    for state, n in await db.execute(
        select(Release.state, func.count())
        .where(Release.state.in_(list(backlog)))
        .group_by(Release.state)
    ):
        backlog[state] = n
    source = c.owners["source"].model
    backlog["sources_due"] = await db.scalar(
        select(func.count())
        .select_from(Release)
        .join(source, source.release_id == Release.id)
        .where(
            Release.state.in_(("approved", "published")),
            or_(
                Release.review_due <= now.date() + timedelta(days=30),
                Release.effective_until <= now.date() + timedelta(days=30),
                c.missing_source_evidence(),
            ),
        )
    )
    missing = []
    for k, owner in c.owners.items():
        m = owner.model
        doc = m.document
        checks = [doc["rights_record"].astext.is_(None), doc["reuse"].astext == "pending"]
        if k in ("source", "guide", "rule"):
            checks.extend(
                [
                    doc["evidence"]["attribution"].astext.is_(None),
                    doc["evidence"]["restrictions"].astext.is_(None),
                ]
            )
        missing.append(select(m.release_id).where(or_(*checks)))
    incomplete = union_all(*missing).subquery()
    backlog["missing_licensing"] = await db.scalar(
        select(func.count())
        .select_from(Release)
        .join(incomplete, incomplete.c.release_id == Release.id)
        .where(Release.state.in_(("draft", "in_review", "approved", "published")))
    )
    imports: Data = dict(validated=0, invalid=0, completed=0, stale=0, failed=0)
    for outcome, n in await db.execute(
        select(ImportEvent.outcome, func.count())
        .where(ImportEvent.at >= start, ImportEvent.at < now)
        .group_by(ImportEvent.outcome)
    ):
        imports[outcome] = n
    return dict(
        as_of=now.isoformat(),
        days=days,
        metrics=metrics,
        trend=trend,
        inventory=inventory,
        backlog=backlog,
        imports=imports,
    )
