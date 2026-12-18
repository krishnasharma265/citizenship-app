"""One transaction per editorial command. Reads always enforce transitive visibility."""

from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from sqlalchemy import func, or_, select, text, true
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from citizenpath.content import Document, Kind, Locale, Ref
from citizenpath.infrastructure.content import Snapshots
from citizenpath.modules.authentication.public import Actor
from citizenpath.modules.learning.public import Concept
from citizenpath.modules.legal_content.public import Source
from citizenpath.modules.questions.public import Pool, Question

from .models import Audit, Identity, Link, Release
from .public import Bundle, Decision, Item, Problem, acyclic, fingerprint, parse, transition


def require(actor: Actor, capability: str) -> None:
    if not actor.permits(capability):
        raise Problem("forbidden", status=403)


def today_utc() -> date:
    return datetime.now(UTC).date()


def expired(row: Release, today: date) -> bool:
    return row.review_due <= today or (
        row.effective_until is not None and row.effective_until <= today
    )


def visible(today: date) -> ColumnElement[bool]:
    # Only current published releases may satisfy pins. UNION deduplicates ancestors.
    invalid = (
        select(Release.id.label("id"))
        .where(
            or_(
                Release.state != "published",
                Release.review_due <= today,
                Release.effective_until <= today,
                Release.effective_from > today,
            )
        )
        .cte("invalid", recursive=True)
    )
    invalid = invalid.union(select(Link.owner).join(invalid, Link.target == invalid.c.id))
    return ~Release.id.in_(select(invalid.c.id))


class Catalog:
    def __init__(self, db: AsyncSession, owners: dict[str, Snapshots]) -> None:
        self.db = db
        self.owners = owners

    async def serialize_writes(self) -> None:
        # Serialize the modest editorial write stream, never learner traffic.
        await self.db.execute(text("SELECT pg_advisory_xact_lock(417004)"))

    def record(self, row: Release, actor: Actor, action: str, reason: str) -> None:
        self.db.add(
            Audit(
                release_id=row.id,
                actor=actor.profile.id,
                action=action,
                reason=reason,
                at=datetime.now(UTC),
            )
        )

    async def validate_graph(self, items: list[Item]) -> None:
        if not any(isinstance(item, Concept) for item in items):
            return
        latest = (
            select(Release.key, func.max(Release.revision).label("n"))
            .join(Identity)
            .where(Identity.kind == "concept", Release.state != "rejected")
            .group_by(Release.key)
            .subquery()
        )
        from sqlalchemy.orm import aliased

        target = aliased(Release)
        pairs = await self.db.execute(
            select(Release.key, target.key)
            .join(latest, (Release.key == latest.c.key) & (Release.revision == latest.c.n))
            .join(Link, Link.owner == Release.id)
            .join(target, Link.target == target.id)
            .join(Identity, Identity.key == target.key)
            .where(Identity.kind == "concept")
        )
        edges: dict[str, set[str]] = {}
        for key, dep in pairs:
            edges.setdefault(key, set()).add(dep)
        for item in items:
            if isinstance(item, Concept):
                edges[item.key] = {ref.key for ref in item.prerequisites}
        acyclic(edges)

    async def ingest(self, actor: Actor, bundle: Bundle) -> list[dict[str, object]]:
        require(actor, "content:write")
        await self.serialize_writes()
        wanted = {r.key for item in bundle.items for _, r in item.links()} | {
            i.key for i in bundle.items
        }
        identities = {
            v.key: v
            for v in await self.db.scalars(select(Identity).where(Identity.key.in_(wanted)))
        }
        previous = {
            (r.key, r.revision): r
            for r in await self.db.scalars(select(Release).where(Release.key.in_(wanted)))
        }
        last: dict[str, int] = {}
        for key, number in previous:
            last[key] = max(last.get(key, 0), number)
        new: list[Item] = []
        report: list[dict[str, object]] = []
        for item in bundle.items:
            identity = identities.get(item.key)
            pool = item.pool if isinstance(item, Question) else None
            if identity and (identity.kind != item.kind or identity.pool != pool):
                raise Problem("identity_conflict", item.key)
            if not identity:
                identity = Identity(key=item.key, kind=item.kind, pool=pool)
                identities[item.key] = identity
                self.db.add(identity)
            current = previous.get(item.identity)
            if current and current.fingerprint != fingerprint(item):
                raise Problem("revision_conflict", item.key)
            created = current is None
            if not current:
                if item.revision != last.get(item.key, 0) + 1:
                    raise Problem("revision_sequence", item.key)
                current = Release(
                    id=uuid4(),
                    key=item.key,
                    revision=item.revision,
                    author=actor.profile.id,
                    state="draft",
                    version=1,
                    position=item.position,
                    effective_from=item.effective_from,
                    effective_until=item.effective_until,
                    review_due=item.review_due,
                    fingerprint=fingerprint(item),
                )
                previous[item.identity] = current
                new.append(item)
            report.append(
                {
                    "key": item.key,
                    "id": current.id,
                    "revision": item.revision,
                    "result": "created" if created else "unchanged",
                }
            )
        await self.validate_graph(new)
        await self.db.flush()
        self.db.add_all([previous[item.identity] for item in new])
        await self.db.flush()
        for item in new:
            release = previous[item.identity]
            for expected, ref in item.links():
                target = previous.get(ref.identity)
                if not target or identities[ref.key].kind != expected:
                    raise Problem("invalid_reference", item.key, 422)
                self.db.add(Link(owner=release.id, target=target.id))
            self.owners[item.kind].add(release.id, item.model_dump(mode="json"))
            self.record(release, actor, "draft", "import")
        await self.db.flush()
        return report

    async def _get(self, identity: UUID) -> tuple[Release, Document]:
        pair = (
            await self.db.execute(
                select(Release, Identity.kind).join(Identity).where(Release.id == identity)
            )
        ).one_or_none()
        if not pair:
            raise Problem("not_found", status=404)
        row, kind = pair
        return row, parse((await self.owners[kind].fetch([row.id]))[row.id])

    async def review(self, actor: Actor, identity: UUID) -> tuple[Release, Document]:
        if not (actor.permits("content:write") or actor.permits("content:approve")):
            raise Problem("forbidden", status=403)
        return await self._get(identity)

    async def decide(self, actor: Actor, identity: UUID, decision: Decision) -> str:
        require(actor, "content:write" if decision.action == "submit" else "content:approve")
        await self.serialize_writes()
        row, doc = await self._get(identity)
        today = today_utc()
        if row.version != decision.version:
            raise Problem("stale_version", status=412)
        state = transition(row.author, actor.profile.id, row.state, decision.action)
        if state == "published":
            if not doc.cleared(today):
                raise Problem("verification_or_rights_missing", doc.key)
            missing = await self.db.scalar(
                select(Link.target)
                .join(Release, Release.id == Link.target)
                .where(Link.owner == identity, ~visible(today))
                .limit(1)
            )
            if missing:
                raise Problem("unavailable_dependency", doc.key)
            if await self.db.scalar(
                select(Release.id).where(
                    Release.key == row.key,
                    Release.revision > row.revision,
                    Release.state.in_(("published", "withdrawn", "superseded")),
                )
            ):
                raise Problem("obsolete_revision", row.key)
            current = await self.db.scalar(
                select(Release).where(Release.key == row.key, Release.state == "published")
            )
            if current:
                current.state = "superseded"
                current.version += 1
                self.record(current, actor, "supersede", decision.reason)
                await self.db.flush()
        if state in {"published", "rejected"}:
            row.reviewer = actor.profile.id
        row.state = state
        row.version += 1
        self.record(row, actor, decision.action, decision.reason)
        await self.db.flush()
        return state

    async def audit(self, actor: Actor, after: int) -> list[dict[str, object]]:
        require(actor, "audit:read")
        return [
            {
                "id": r.id,
                "actor": r.actor,
                "release": r.release_id,
                "action": r.action,
                "reason": r.reason,
                "at": r.at,
            }
            for r in await self.db.scalars(
                select(Audit).where(Audit.id > after).order_by(Audit.id).limit(100)
            )
        ]

    async def browse(
        self, kind: Kind, key: str | None = None, related: str | None = None, offset: int = 0
    ) -> list[Document]:
        if kind not in {"chapter", "topic", "concept", "guide", "lesson"}:
            raise Problem("not_found", status=404)
        return [d for _, d in await self._published(kind, key=key, related=related, offset=offset)]

    async def _published(
        self,
        kind: Kind,
        limit: int = 50,
        key: str | None = None,
        revision: int | None = None,
        pool: Pool | None = None,
        related: str | None = None,
        offset: int = 0,
    ) -> list[tuple[UUID, Document]]:
        today = today_utc()
        stmt = (
            select(Release.id)
            .join(Identity)
            .where(Identity.kind == kind, Release.state == "published", visible(today))
        )
        if key:
            stmt = stmt.where(Release.key == key)
        if revision is not None:
            stmt = stmt.where(Release.revision == revision)
        if pool:
            stmt = stmt.where(Identity.pool == pool)
        if related:
            target_kind = {"question": "concept", "concept": "topic", "topic": "chapter"}.get(kind)
            stmt = stmt.where(
                Release.id.in_(
                    select(Link.owner)
                    .join(Release, Release.id == Link.target)
                    .join(Identity, Identity.key == Release.key)
                    .where(
                        Release.key == related,
                        Identity.kind == target_kind if target_kind else true(),
                    )
                    .correlate(None)
                )
            )
        ids = list(
            await self.db.scalars(
                stmt.order_by(Release.position, Release.key).limit(limit).offset(offset)
            )
        )
        if not ids:
            return []
        documents = await self.owners[kind].fetch(ids)
        return [(i, parse(documents[i])) for i in ids]

    async def resolve(self, ref: Ref, locale: Locale) -> dict[str, object] | None:
        result = await self._published("source", 1, ref.key, ref.revision)
        if not result:
            return None
        source = result[0][1]
        assert isinstance(source, Source)
        return source.reference(locale)

    async def select_questions(
        self, pool: Pool, locale: Locale, limit: int, concept: str | None = None
    ) -> list[dict[str, object]]:
        if pool not in ("practice", "mock") or not 1 <= limit <= 100:
            raise Problem("invalid_selection", status=422)
        results = await self._published("question", limit, pool=pool, related=concept)
        return [doc.prompt_only(i, locale) for i, doc in results if isinstance(doc, Question)]
