"""One transaction per editorial command. Reads always enforce transitive visibility."""

from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import String, Uuid, any_, case, func, literal, or_, select, text, true, tuple_
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.sql.selectable import CTE

from citizenpath.content import Document, Kind, Locale, Ref
from citizenpath.infrastructure.content import Snapshots
from citizenpath.modules.authentication.public import Actor
from citizenpath.modules.citizenship_guidance.public import Guide
from citizenpath.modules.examinations.public import CURRENT, Proposal
from citizenpath.modules.learning.public import Concept, Lesson
from citizenpath.modules.legal_content.public import Rule, Source
from citizenpath.modules.progress.public import Curriculum
from citizenpath.modules.questions.public import Pool, Question, Selection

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


TEST_PREFIX = "synthetic8d-"


def _invalid_releases(today: date, testing: bool) -> CTE:
    # Only current published releases may satisfy pins. UNION deduplicates ancestors.
    invalid = (
        select(Release.id.label("id"))
        .where(
            or_(
                Release.state != "published",
                Release.key.startswith(TEST_PREFIX) if not testing else literal(False),
                Release.review_due <= today,
                Release.effective_until <= today,
                Release.effective_from > today,
            )
        )
        .cte("invalid", recursive=True)
    )
    return invalid.union(select(Link.owner).join(invalid, Link.target == invalid.c.id))


def visible(today: date, *, testing: bool = False) -> ColumnElement[bool]:
    invalid = _invalid_releases(today, testing)
    return ~Release.id.in_(select(invalid.c.id))


class Catalog:
    def __init__(
        self, db: AsyncSession, owners: dict[str, Snapshots], *, testing: bool = False
    ) -> None:
        self.request_id = uuid4()
        self.testing = testing
        self.db = db
        self.owners = owners

    async def serialize_writes(self) -> None:
        # Serialize the modest editorial write stream, never learner traffic.
        await self.db.execute(text("SELECT pg_advisory_xact_lock(417004)"))

    def record(
        self,
        row: Release,
        actor: Actor,
        action: str,
        reason: str,
        previous: str | None = None,
        decision: Decision | None = None,
    ) -> None:
        self.db.add(
            Audit(
                release_id=row.id,
                request_id=self.request_id,
                outcome=row.state,
                previous_state=previous,
                reviewer=row.reviewer or (actor.profile.id if action == "comment" else None),
                comment=decision.comment if decision else None,
                bilingual=decision.bilingual if action == "approve" and decision else None,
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
        if not self.testing and (
            any(key.startswith(TEST_PREFIX) for key in wanted)
            or any((item.rights_record or "").startswith(TEST_PREFIX) for item in bundle.items)
        ):
            raise Problem("test_inventory_only", status=422)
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
            if item.key == "canada-mock" and not isinstance(item, Proposal):
                raise Problem("identity_conflict", item.key)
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
                baseline = CURRENT.revision if isinstance(item, Proposal) else 0
                if item.revision != max(last.get(item.key, 0), baseline) + 1:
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

    def missing_source_evidence(self) -> ColumnElement[bool]:
        """Older source pins need new evidence before they can support new decisions."""
        source = self.owners["source"].model
        doc = source.document
        missing = (
            select(source.release_id.label("id"))
            .where(
                or_(
                    doc["classification"].astext.is_(None),
                    doc["classification"].astext.not_in(("legislation", "administrative")),
                    doc["evidence"]["verification_record"].astext.is_(None),
                    doc["evidence"]["attribution"].astext.is_(None),
                    doc["evidence"]["restrictions"].astext.is_(None),
                )
            )
            .cte("missing_source", recursive=True)
        )
        missing = missing.union(select(Link.owner).join(missing, Link.target == missing.c.id))
        return Release.id.in_(select(missing.c.id))

    async def legal_index(
        self,
        actor: Actor,
        kind: str,
        search: str,
        state: str | None,
        key: str | None,
        classification: str | None,
        status: str | None,
        offset: int,
        limit: int,
    ) -> dict[str, object]:
        self.require_editorial(actor)
        today = today_utc()
        model = self.owners[kind].model
        doc = model.document
        title = doc["statement" if kind == "rule" else "title"]
        category = doc["classification" if kind == "source" else "category"].astext
        other = aliased(Release)
        latest = (
            select(func.max(other.revision))
            .where(other.key == Release.key)
            .correlate(Release)
            .scalar_subquery()
        )
        live = visible(today, testing=self.testing)
        incomplete = or_(
            doc["evidence"]["verification_record"].astext.is_(None),
            doc["evidence"]["attribution"].astext.is_(None),
            doc["evidence"]["restrictions"].astext.is_(None),
            category.is_(None) if kind != "rule" else literal(False),
        )
        unavailable = Release.id.in_(
            select(Link.owner).where(
                Link.target.in_(select(Release.id).where(~live).correlate(None))
            )
        )
        affected = Release.state.in_(("approved", "published")) & (
            unavailable | self.missing_source_evidence()
        )
        status_expr = case(
            (Release.state == "withdrawn", "withdrawn"),
            (Release.state == "superseded", "superseded"),
            (or_(Release.review_due <= today, Release.effective_until <= today), "expired"),
            (incomplete, "unverified"),
            (affected, "affected"),
            (
                Release.state.in_(("approved", "published")) & Release.reviewer.is_not(None),
                "verified",
            ),
            else_="unverified",
        )
        stmt = select(Release, title, category, status_expr, latest).join(
            model, model.release_id == Release.id
        )
        if key:
            stmt = stmt.where(Release.key == key)
        if state:
            stmt = stmt.where(Release.state == state)
        if classification:
            stmt = stmt.where(category == classification)
        if search:
            fields = [
                Release.key,
                title["en"].astext,
                title["fr"].astext,
                doc["legal_reference"].astext,
                doc["url"].astext,
                doc["authority"]["en"].astext,
                doc["authority"]["fr"].astext,
            ]
            stmt = stmt.where(or_(*(field.icontains(search, autoescape=True) for field in fields)))
        if status == "due":
            stmt = stmt.where(
                Release.state.in_(("approved", "published")),
                or_(
                    Release.review_due <= today + timedelta(days=30),
                    Release.effective_until <= today + timedelta(days=30),
                    incomplete,
                    affected,
                ),
            )
        elif status:
            stmt = stmt.where(status_expr == status)
        order = (
            (Release.revision.desc(),)
            if key
            else (Release.review_due, Release.key, Release.revision.desc())
        )
        rows = (await self.db.execute(stmt.order_by(*order).offset(offset).limit(limit + 1))).all()
        return dict(
            more=len(rows) > limit,
            items=[
                dict(
                    id=r.id,
                    key=r.key,
                    revision=r.revision,
                    latest=n,
                    title=t,
                    classification=c,
                    status=v,
                    state=r.state,
                    due=r.review_due,
                    reviewer=r.reviewer,
                )
                for r, t, c, v, n in rows[:limit]
            ],
        )

    async def impact(
        self, actor: Actor, identity: UUID, affected: bool, offset: int, limit: int
    ) -> dict[str, object]:
        self.require_editorial(actor)
        row, doc = await self._get(identity)
        if not isinstance(doc, Source):
            raise Problem("not_found", status=404)
        deps = (
            select(Link.owner.label("id"))
            .where(Link.target == row.id)
            .cte("dependents", recursive=True)
        )
        deps = deps.union(select(Link.owner).join(deps, Link.target == deps.c.id))
        live = visible(today_utc(), testing=self.testing)
        stmt = (
            select(Release, Identity.kind, live)
            .join(Identity)
            .where(Release.id.in_(select(deps.c.id)))
        )
        if affected:
            stmt = stmt.where(Release.state == "published", ~live)
        rows = (
            await self.db.execute(
                stmt.order_by(Release.key, Release.revision.desc()).offset(offset).limit(limit + 1)
            )
        ).all()
        return dict(
            more=len(rows) > limit,
            items=[
                dict(id=r.id, key=r.key, revision=r.revision, kind=k, state=r.state, visible=v)
                for r, k, v in rows[:limit]
            ],
        )

    async def queue(
        self,
        actor: Actor,
        kind: Kind | None,
        state: str | None,
        language: Locale | None,
        search: str,
        offset: int,
        limit: int,
    ) -> dict[str, object]:
        self.require_editorial(actor)
        stmt = select(Release, Identity.kind).join(Identity)
        if state:
            stmt = stmt.where(Release.state == state)
        if kind:
            stmt = stmt.where(Identity.kind == kind)
        if search or language:
            matches = []
            for k, owner in self.owners.items():
                if kind and k != kind:
                    continue
                model = owner.model
                doc = model.document
                criteria = []
                if language:
                    # All translated documents require both locales. Proposals declare a subset.
                    if k == "specification":
                        stmt = stmt.where(
                            or_(
                                Identity.kind != "specification",
                                Release.id.in_(
                                    select(model.release_id).where(
                                        doc["languages"].op("?")(language)
                                    )
                                ),
                            )
                        )
                    fields = [language]
                else:
                    fields = ["en", "fr"]
                if search:
                    criteria = [
                        doc[f][lang].astext.icontains(search, autoescape=True)
                        for lang in fields
                        for f in ("title", "prompt", "statement")
                    ]
                    matches.append(Release.id.in_(select(model.release_id).where(or_(*criteria))))
            if search:
                stmt = stmt.where(or_(Release.key.icontains(search, autoescape=True), *matches))
        rows = (
            await self.db.execute(
                stmt.order_by(Release.review_due, Release.key, Release.revision.desc())
                .offset(offset)
                .limit(limit + 1)
            )
        ).all()
        return dict(
            more=len(rows) > limit,
            items=[
                dict(
                    id=r.id,
                    key=r.key,
                    revision=r.revision,
                    kind=k,
                    state=r.state,
                    due=r.review_due,
                    reviewer=r.reviewer,
                )
                for r, k in rows[:limit]
            ],
        )

    async def blockers(self, row: Release, doc: Document, today: date) -> list[str]:
        issues = []
        if isinstance(doc, Proposal):
            issues.append("specification_activation_disabled")
        if not self.testing and doc.key.startswith(TEST_PREFIX):
            issues.append("test_inventory_only")
        if not doc.cleared(today):
            issues.append("verification_or_rights_missing")
            if doc.reuse == "pending" or not doc.rights_record:
                issues.append("missing_license")
            if not doc.verified_on or doc.verified_on > today or today >= doc.review_due:
                issues.append("verification_outdated")
            if (
                (doc.kind == "rule" and not doc.effective_from)
                or (doc.effective_from and doc.effective_from > today)
                or (doc.effective_until and today >= doc.effective_until)
            ):
                issues.append("outside_effective_dates")
        if isinstance(doc, Source | Rule | Guide):
            if not doc.evidence or not doc.evidence.verification_record:
                issues.append("missing_verification_record")
            if not doc.evidence or not doc.evidence.attribution or not doc.evidence.restrictions:
                issues.append("missing_usage_terms")
        if isinstance(doc, Source):
            if doc.classification not in ("legislation", "administrative"):
                issues.append("noncurrent_source")
            if doc.classification == "legislation" and (
                not doc.legal_reference or not doc.effective_from
            ):
                issues.append("legislative_scope_required")
        if isinstance(doc, Guide) and not doc.category:
            issues.append("guide_category_required")
        if not isinstance(doc, Source) and await self.db.scalar(
            select(Release.id).where(Release.id == row.id, self.missing_source_evidence())
        ):
            issues.append("source_reverification_required")
        if await self.db.scalar(
            select(Link.target)
            .join(Release, Release.id == Link.target)
            .where(Link.owner == row.id, ~visible(today, testing=self.testing))
            .limit(1)
        ):
            issues.append("unavailable_dependency")
        if await self.db.scalar(
            select(Release.id)
            .where(Release.key == row.key, Release.revision > row.revision)
            .limit(1)
        ):
            issues.append("obsolete_revision")
        return issues

    async def dossier(self, actor: Actor, identity: UUID) -> dict[str, object]:
        row, doc = await self.review(actor, identity)
        previous = await self.db.scalar(
            select(Release.id).where(Release.key == row.key, Release.revision == row.revision - 1)
        )
        links = []
        for dep, live in await self.db.execute(
            select(Release, visible(today_utc(), testing=self.testing))
            .join(Link, Link.target == Release.id)
            .where(Link.owner == identity)
        ):
            links.append(
                dict(
                    id=dep.id,
                    key=dep.key,
                    revision=dep.revision,
                    visible=live,
                    source=(await self._get(dep.id))[1]
                    if any(k == "source" and ref.key == dep.key for k, ref in doc.links())
                    else None,
                )
            )
        history = (
            await self.db.scalars(
                select(Audit).where(Audit.release_id == identity).order_by(Audit.id)
            )
        ).all()
        return dict(
            id=row.id,
            document=doc,
            version=row.version,
            state=row.state,
            author=row.author,
            reviewer=row.reviewer,
            previous=(await self._get(previous))[1] if previous else None,
            links=links,
            blockers=await self.blockers(row, doc, today_utc()),
            history=[
                dict(
                    action=a.action,
                    actor=a.actor,
                    at=a.at,
                    reason=a.reason,
                    comment=a.comment,
                    outcome=a.outcome,
                    bilingual=a.bilingual,
                )
                for a in history
            ],
        )

    async def decide(self, actor: Actor, identity: UUID, decision: Decision) -> str:
        require(actor, "content:write" if decision.action == "submit" else "content:approve")
        await self.serialize_writes()
        row, doc = await self._get(identity)
        today = today_utc()
        if row.version != decision.version:
            raise Problem("stale_version", status=412)
        state = transition(row.author, actor.profile.id, row.state, decision.action)
        previous = row.state
        if (
            decision.action in {"correct", "comment", "withdraw"}
            and not (decision.comment or "").strip()
        ):
            raise Problem("comment_required", status=422)
        if isinstance(doc, Proposal) and state == "in_review" and decision.action == "submit":
            if await self.available_mock(doc.formats) < doc.count:
                raise Problem("insufficient_mock_inventory")
            if expired(row, today):
                raise Problem("expired_specification")
        if state in {"approved", "published"}:
            issues = await self.blockers(row, doc, today)
            if issues:
                code = issues[0]
                raise Problem(
                    code,
                    doc.key,
                    403
                    if code == "specification_activation_disabled"
                    else 422
                    if code == "test_inventory_only"
                    else 409,
                )
            if state == "approved" and not decision.bilingual:
                raise Problem("bilingual_review_required", status=422)
        if state == "published":
            if (
                not row.reviewer
                or row.reviewer == row.author
                or not await self.db.scalar(
                    select(Audit.id).where(
                        Audit.release_id == identity,
                        Audit.action == "approve",
                        Audit.actor == row.reviewer,
                        Audit.bilingual.is_(True),
                    )
                )
            ):
                raise Problem("independent_review_required", status=403)
            current = await self.db.scalar(
                select(Release).where(Release.key == row.key, Release.state == "published")
            )
            if current:
                current.state = "superseded"
                current.version += 1
                self.record(current, actor, "supersede", decision.reason, "published")
                await self.db.flush()
        if state in {"approved", "rejected"}:
            row.reviewer = actor.profile.id
        row.state = state
        row.version += 1
        self.record(row, actor, decision.action, decision.reason, previous, decision)
        await self.db.flush()
        return state

    async def audit(self, actor: Actor, after: int) -> list[dict[str, object]]:
        require(actor, "audit:read")
        return [
            {
                "id": r.id,
                "actor": r.actor,
                "release": r.release_id,
                "key": key,
                "revision": revision,
                "outcome": r.outcome,
                "previous_state": r.previous_state,
                "reviewer": r.reviewer,
                "comment": r.comment,
                "bilingual": r.bilingual,
                "request_id": r.request_id.hex if r.request_id else None,
                "action": r.action,
                "reason": r.reason,
                "at": r.at,
            }
            for r, key, revision in await self.db.execute(
                select(Audit, Release.key, Release.revision)
                .join(Release)
                .where(Audit.id > after)
                .order_by(Audit.id)
                .limit(100)
            )
        ]

    async def available_mock(self, formats: tuple[str, ...]) -> int:
        model = self.owners["question"].model
        return int(
            await self.db.scalar(
                select(func.count())
                .select_from(Release)
                .join(Identity)
                .join(model, model.release_id == Release.id)
                .where(
                    Identity.pool == "mock",
                    visible(today_utc(), testing=self.testing),
                    model.document["format"].astext.in_(formats),
                )
            )
            or 0
        )

    async def specifications(self, actor: Actor, offset: int, limit: int) -> dict[str, object]:
        self.require_editorial(actor)
        model = self.owners["specification"].model
        rows = (
            await self.db.execute(
                select(Release, model.document)
                .join(model, model.release_id == Release.id)
                .order_by(Release.revision.desc())
                .offset(offset)
                .limit(limit + 1)
            )
        ).all()
        latest = await self.db.scalar(
            select(func.max(Release.revision)).where(Release.key == "canada-mock")
        )
        return dict(
            baseline=CURRENT.model_dump(mode="json"),
            latest=max(CURRENT.revision, latest or 0),
            inventory={fmt: await self.available_mock((fmt,)) for fmt in CURRENT.formats},
            more=len(rows) > limit,
            items=[
                dict(
                    id=row.id, document=doc, author=row.author, state=row.state, version=row.version
                )
                for row, doc in rows[:limit]
            ],
        )

    @staticmethod
    def require_editorial(actor: Actor) -> None:
        if not (actor.permits("content:write") or actor.permits("content:approve")):
            raise Problem("forbidden", status=403)

    async def questions(
        self,
        actor: Actor,
        pool: Pool,
        search: str,
        key: str | None,
        state: str | None,
        difficulty: str | None,
        fmt: str | None,
        chapter: str | None,
        topic: str | None,
        offset: int,
        limit: int,
    ) -> dict[str, object]:
        self.require_editorial(actor)
        model = self.owners["question"].model
        doc = model.document
        # Join the unique invalid IDs once. A projected NOT IN can rescan the
        # recursive result for every facet and every question after large imports.
        invalid = _invalid_releases(today_utc(), self.testing)
        # Follow exact revision links. Never join against a newer parent by key.
        query = (
            select(
                Release.id.label("id"),
                Release.state.label("state"),
                doc["difficulty"].astext.label("difficulty"),
                doc["format"].astext.label("format"),
                invalid.c.id.is_(None).label("eligible"),
            )
            .select_from(Release)
            .outerjoin(invalid, invalid.c.id == Release.id)
            .join(Identity, Identity.key == Release.key)
            .join(model, model.release_id == Release.id)
            .where(Identity.pool == pool)
        )
        parent = Release.id
        for kind, wanted in (("concept", None), ("topic", topic), ("chapter", chapter)):
            edge, node, resource = aliased(Link), aliased(Release), aliased(Identity)
            query = (
                query.join_from(Release, edge, edge.owner == parent)
                .join(node, node.id == edge.target)
                .join(resource, resource.key == node.key)
                .where(resource.kind == kind)
                .add_columns(node.key.label(kind))
            )
            if wanted:
                query = query.where(node.key == wanted)
            parent = node.id
        if key:
            query = query.where(Release.key == key)
        if state:
            query = query.where(Release.state == state)
        if difficulty:
            query = query.where(doc["difficulty"].astext == difficulty)
        if fmt:
            query = query.where(doc["format"].astext == fmt)
        if search:
            query = query.where(
                or_(
                    Release.key.icontains(search, autoescape=True),
                    doc["prompt"]["en"].astext.icontains(search, autoescape=True),
                    doc["prompt"]["fr"].astext.icontains(search, autoescape=True),
                )
            )
        matches = query.cte("matches")
        groups = (
            await self.db.execute(
                select(
                    matches.c.state,
                    matches.c.difficulty,
                    matches.c.format,
                    matches.c.eligible,
                    func.count(matches.c.id.distinct()),
                    func.count(matches.c.chapter.distinct()),
                    func.count(matches.c.topic.distinct()),
                ).group_by(
                    func.grouping_sets(
                        # Split facets without counting a multi-concept question twice.
                        tuple_(matches.c.state),
                        tuple_(matches.c.difficulty),
                        tuple_(matches.c.format),
                        tuple_(),
                    ),
                    matches.c.eligible,
                )
            )
        ).all()
        stats: dict[str, dict[str, int]] = {
            "states": {},
            "difficulty": {},
            "formats": {},
            "eligible_formats": {},
        }
        total = eligible = chapters = topics = 0
        for status, level, form, live, n, nc, nt in groups:
            if not (status or level or form):
                total += n
                if live:
                    eligible, chapters, topics = n, nc, nt
            for field, value in (
                ("states", status),
                ("difficulty", level),
                ("formats", form),
                ("eligible_formats", form if live else None),
            ):
                if value:
                    stats[field][value] = stats[field].get(value, 0) + n
        other = aliased(Release)
        latest = (
            select(func.max(other.revision))
            .where(other.key == Release.key)
            .correlate(Release)
            .scalar_subquery()
        )
        membership = select(matches.c.id, matches.c.eligible).distinct().subquery()
        order = (Release.revision.desc(),) if key else (Release.key, Release.revision.desc())
        rows = (
            await self.db.execute(
                select(
                    Release,
                    doc["prompt"],
                    doc["format"].astext,
                    doc["difficulty"].astext,
                    latest,
                    membership.c.eligible,
                )
                .join(model, model.release_id == Release.id)
                .join(membership, membership.c.id == Release.id)
                .order_by(*order)
                .offset(offset)
                .limit(limit + 1)
            )
        ).all()
        return dict(
            total=total,
            eligible=eligible,
            chapters=chapters,
            topics=topics,
            languages={"en": eligible, "fr": eligible},
            **stats,
            more=len(rows) > limit,
            items=[
                dict(
                    id=row.id,
                    key=row.key,
                    revision=row.revision,
                    latest=last,
                    author=row.author,
                    version=row.version,
                    state=row.state,
                    prompt=prompt,
                    format=style,
                    difficulty=level,
                    visible=live,
                )
                for row, prompt, style, level, last, live in rows[:limit]
            ],
        )

    async def learning_index(
        self,
        actor: Actor,
        kind: str,
        search: str,
        state: str | None,
        key: str | None,
        revision: int | None,
        offset: int,
        limit: int,
    ) -> dict[str, object]:
        if not (actor.permits("content:write") or actor.permits("content:approve")):
            raise Problem("forbidden", status=403)
        if kind not in {"chapter", "topic", "concept", "lesson", "source"}:
            raise Problem("invalid_kind", status=422)
        snapshot = self.owners[kind].model
        title = snapshot.document["title"]
        other = aliased(Release)
        latest = (
            select(func.max(other.revision))
            .where(other.key == Release.key)
            .correlate(Release)
            .scalar_subquery()
        )
        dependents = (
            select(func.count())
            .select_from(Link)
            .where(Link.target == Release.id)
            .correlate(Release)
            .scalar_subquery()
        )
        stmt = select(
            Release,
            title,
            latest,
            dependents,
            visible(today_utc(), testing=self.testing),
            snapshot.document["chapter"],
            snapshot.document["topic"],
        ).join(snapshot, snapshot.release_id == Release.id)
        if key:
            stmt = stmt.where(Release.key == key)
        if revision is not None:
            stmt = stmt.where(Release.revision == revision)
        if state:
            stmt = stmt.where(Release.state == state)
        if search:
            stmt = stmt.where(
                or_(
                    Release.key.icontains(search, autoescape=True),
                    title["en"].astext.icontains(search, autoescape=True),
                    title["fr"].astext.icontains(search, autoescape=True),
                )
            )
        order = (
            (Release.revision.desc(),)
            if key
            else (Release.position, Release.key, Release.revision.desc())
        )
        rows = (await self.db.execute(stmt.order_by(*order).offset(offset).limit(limit + 1))).all()
        return {
            "more": len(rows) > limit,
            "items": [
                dict(
                    id=row.id,
                    key=row.key,
                    revision=row.revision,
                    latest=last,
                    version=row.version,
                    author=row.author,
                    title=label,
                    state=row.state,
                    position=row.position,
                    review_due=row.review_due,
                    visible=available,
                    dependents=count,
                    chapter=chapter,
                    topic=topic,
                )
                for row, label, last, count, available, chapter, topic in rows[:limit]
            ],
        }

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
            .where(
                Identity.kind == kind,
                Release.state == "published",
                visible(today, testing=self.testing),
            )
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

    async def candidates(self, filters: Selection) -> list[UUID]:
        # One nested path keeps combined filters on the same linked concept.
        from sqlalchemy.orm import aliased

        stmt = (
            select(Release.id)
            .join(Identity)
            .where(
                Identity.pool == "practice",
                Release.state == "published",
                visible(today_utc(), testing=self.testing),
            )
        )
        if filters.difficulty:
            model = self.owners["question"].model
            stmt = stmt.join(model, model.release_id == Release.id).where(
                model.document["difficulty"].astext == filters.difficulty
            )
        if filters.chapter or filters.topic or filters.concept:
            parent = Release.id
            for kind, key in (
                ("concept", filters.concept),
                ("topic", filters.topic),
                ("chapter", filters.chapter),
            ):
                edge = aliased(Link)
                node = aliased(Release)
                resource = aliased(Identity)
                stmt = (
                    stmt.join_from(Release, edge, edge.owner == parent)
                    .join(node, node.id == edge.target)
                    .join(resource, resource.key == node.key)
                    .where(resource.kind == kind)
                )
                if key:
                    stmt = stmt.where(node.key == key)
                parent = node.id
                if (kind == "concept" and not filters.topic and not filters.chapter) or (
                    kind == "topic" and not filters.chapter
                ):
                    break
        pool = stmt.distinct().subquery()
        return list(
            await self.db.scalars(select(pool.c.id).order_by(func.random()).limit(filters.length))
        )

    async def pinned(self, revision: UUID) -> Question | None:
        # Shared readers coexist. Editorial transitions take the exclusive counterpart.
        await self.db.execute(text("SELECT pg_advisory_xact_lock_shared(417004)"))
        found = await self.db.scalar(
            select(Release.id)
            .join(Identity)
            .where(
                Identity.pool == "practice",
                Release.id == revision,
                visible(today_utc(), testing=self.testing),
            )
        )
        if found is None:
            return None
        doc = parse((await self.owners["question"].fetch([revision]))[revision])
        return doc if isinstance(doc, Question) and doc.pool == "practice" else None

    async def mock_documents(
        self, ids: list[UUID] | None, count: int, formats: tuple[str, ...]
    ) -> dict[UUID, Question]:
        await self.db.execute(text("SELECT pg_advisory_xact_lock_shared(417004)"))
        today = today_utc()
        model = self.owners["question"].model
        active = (
            select(Release.id, Release.key)
            .join(Identity)
            .where(
                Identity.pool == "mock",
                Release.state == "published",
                visible(today, testing=self.testing),
            )
        )
        if ids is None:
            query = (
                active.join(model, model.release_id == Release.id)
                .where(model.document["format"].astext.in_(formats))
                .order_by(func.random())
                .limit(count)
            )
            ids = list(await self.db.scalars(query))
            if len(ids) != count:
                return {}
        pins = list(await self.db.scalars(select(Release).where(Release.id.in_(ids))))
        current = {
            key: rid
            for rid, key in (
                await self.db.execute(active.where(Release.key.in_([p.key for p in pins])))
            )
        }
        documents = await self.owners["question"].fetch(list(set(ids) | set(current.values())))
        for pin in pins:
            latest = current.get(pin.key)
            if latest is None or pin.id not in documents:
                return {}
            if latest != pin.id:
                # Only an editorial revision bump with identical payload is safe.
                if pin.state != "superseded" or expired(pin, today):
                    return {}
                old = dict(documents[pin.id], revision=documents[latest]["revision"])
                if old != documents[latest]:
                    return {}
        return {rid: Question.model_validate(documents[rid]) for rid in ids}

    async def lesson(self, revision: UUID) -> Lesson | None:
        await self.db.execute(text("SELECT pg_advisory_xact_lock_shared(417004)"))
        found = await self.db.scalar(
            select(Release.id)
            .join(Identity)
            .where(
                Identity.kind == "lesson",
                Release.id == revision,
                visible(today_utc(), testing=self.testing),
            )
        )
        if found is None:
            return None
        docs = await self.owners["lesson"].fetch([revision])
        return Lesson.model_validate(docs[revision])

    async def lesson_id(self, doc: Lesson) -> UUID:
        rid: UUID = (
            await self.db.execute(
                select(Release.id).where(Release.key == doc.key, Release.revision == doc.revision)
            )
        ).scalar_one()
        return rid

    async def replacements(
        self, ids: list[UUID], offset: int, limit: int
    ) -> list[tuple[UUID, Question]]:
        await self.db.execute(text("SELECT pg_advisory_xact_lock_shared(417004)"))
        old = aliased(Release)
        keys = select(old.key).where(old.id == any_(literal(ids, ARRAY(Uuid))))
        active = list(
            await self.db.scalars(
                select(Release.id)
                .join(Identity)
                .where(
                    Identity.pool == "practice",
                    Release.key.in_(keys),
                    Release.state == "published",
                    visible(today_utc(), testing=self.testing),
                )
                .order_by(Release.key)
                .offset(offset)
                .limit(limit)
            )
        )
        docs = await self.owners["question"].fetch(active)
        return [(rid, Question.model_validate(docs[rid])) for rid in active]

    async def curriculum(self, refs: set[Ref]) -> Curriculum:
        # Bind historical concepts to their original parent links, never the latest tree.
        today = today_utc()
        current = await self.db.execute(
            select(Identity.kind, Release.key, Release.id)
            .join(Identity, Identity.key == Release.key)
            .where(
                Identity.kind.in_(("chapter", "topic", "concept", "lesson")),
                Release.state == "published",
                visible(today, testing=self.testing),
            )
        )
        keys: dict[str, set[str]] = {
            kind: set() for kind in ("chapter", "topic", "concept", "lesson")
        }
        lessons = []
        for kind, key, rid in current:
            keys[kind].add(key)
            if kind == "lesson":
                lessons.append(rid)
        tree = Curriculum(keys["chapter"], keys["topic"], keys["concept"], {}, {})
        topics = self.owners["topic"].model
        model = self.owners["lesson"].model
        if lessons:
            rows = await self.db.execute(
                select(
                    model.release_id,
                    model.document["topic"],
                    topics.document["chapter"],
                    model.document["concepts"],
                )
                .select_from(model)
                .join(Link, Link.owner == model.release_id)
                .join(topics, topics.release_id == Link.target)
                .where(model.release_id == any_(literal(lessons, ARRAY(Uuid))))
            )
            for rid, topic, chapter, concepts in rows:
                tree.lessons[rid] = (topic["key"], chapter["key"], {c["key"] for c in concepts})
        if refs:
            concept = self.owners["concept"].model
            rows = await self.db.execute(
                select(
                    Release.key,
                    Release.revision,
                    concept.document["topic"],
                    topics.document["chapter"],
                )
                .select_from(Release)
                .join(concept, concept.release_id == Release.id)
                .join(Link, Link.owner == Release.id)
                .join(topics, topics.release_id == Link.target)
                .where(Release.key == any_(literal(list({ref.key for ref in refs}), ARRAY(String))))
            )
            for key, version, topic, chapter in rows:
                tree.paths[Ref(key=key, revision=version)] = (topic["key"], chapter["key"])
        return tree
