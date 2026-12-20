"""Bounded file decoding and draft-only batch planning. Never retain upload bodies."""

import csv
import json
from collections import Counter
from datetime import UTC, datetime, timedelta
from graphlib import CycleError, TopologicalSorter
from hashlib import sha256
from io import StringIO
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from citizenpath.modules.authentication.public import Actor
from citizenpath.modules.citizenship_guidance.public import Guide
from citizenpath.modules.legal_content.public import Source
from citizenpath.modules.questions.public import Question

from .models import Audit, Identity, ImportEvent, Release
from .persistence import TEST_PREFIX, Catalog, require, today_utc
from .public import Bundle, Item, Problem, parse, unique_fields

type Policy = Literal["create", "skip", "revise"]
type Selection = Literal[
    "mixed", "chapter", "topic", "concept", "lesson", "source", "guide", "practice", "mock"
]
type Format = Literal["json", "csv"]
type Data = dict[str, Any]
MAX_BYTES = 2097152
MAX_ROWS = 500
HEADER = ["schema_version", "kind", "key", "revision", "fields"]


def decode(raw: bytes, fmt: Format) -> list[object]:
    if len(raw) > MAX_BYTES:
        raise Problem("file_too_large", status=413)

    def loads(text: str) -> Any:
        return json.loads(text, object_pairs_hook=unique_fields, parse_constant=reject_constant)

    try:
        text = raw.decode("utf-8-sig")
        if "\x00" in text:
            raise ValueError
        rows: list[object] = []
        if fmt == "json":
            payload = loads(text)
            if (
                not isinstance(payload, dict)
                or set(payload) != {"schema_version", "items"}
                or type(payload["schema_version"]) is not int
                or payload["schema_version"] != 1
                or not isinstance(payload["items"], list)
            ):
                raise Problem("expected_v1_bundle", status=422)
            rows = payload["items"]
        else:
            reader = csv.reader(StringIO(text, newline=""), strict=True)
            if next(reader, None) != HEADER:
                raise Problem("invalid_csv_header", status=422)
            for row in reader:
                if len(rows) >= MAX_ROWS:
                    raise Problem("record_limit", status=413)
                try:
                    version, kind, key, revision, fields = row
                    data = loads(fields)
                    if (
                        version != "1"
                        or not isinstance(data, dict)
                        or set(data).intersection(HEADER)
                        or not revision.isascii()
                        or not revision.isdecimal()
                    ):
                        raise ValueError
                    rows.append(dict(data, kind=kind, key=key, revision=int(revision)))
                except ValueError, RecursionError:
                    rows.append(None)
        if not rows:
            raise Problem("empty_import", status=422)
        if len(rows) > MAX_ROWS:
            raise Problem("record_limit", status=413)
        return rows
    except ValueError, csv.Error, RecursionError:
        raise Problem("malformed_file", status=422) from None


def reject_constant(_: str) -> None:
    raise ValueError


def read(rows: list[object], selection: Selection) -> tuple[dict[int, Item], list[Data]]:
    docs = {}
    report: list[Data] = []
    for i, obj in enumerate(rows):
        result: Data = dict(record=i + 1, errors=[], warnings=[], key="", operation="invalid")
        report.append(result)
        if not isinstance(obj, dict):
            result["errors"].append("Expected a v1 record with named fields")
            continue
        try:
            doc = parse(obj)
        except ValidationError as exc:
            for error in exc.errors(include_input=False, include_url=False)[:6]:
                # Unknown field names and rejected values are untrusted and may contain secrets.
                loc = (
                    ".".join(map(str, error["loc"][2:]))
                    if error["type"] != "extra_forbidden"
                    else "record"
                )
                hint = {
                    "missing": "Required field missing",
                    "extra_forbidden": "Remove unknown fields",
                    "string_pattern_mismatch": "Check plain text and stable identifier format",
                    "string_too_short": "Supply nonempty text",
                    "union_tag_invalid": "Unknown content kind",
                    "union_tag_not_found": "Specify kind",
                    "value_error": error["msg"],
                }.get(error["type"], error["type"].replace("_", " "))
                result["errors"].append(f"{loc or 'record'}: {hint}"[:160])
            continue
        result.update(key=doc.key, revision=doc.revision)
        target = doc.pool if isinstance(doc, Question) else doc.kind
        if target in ("rule", "specification") or selection not in ("mixed", target):
            result["errors"].append("Unsupported type or inventory for this selection")
            continue
        docs[i] = doc
    return docs, report


async def plan(
    c: Catalog, rows: list[object], selection: Selection, policy: Policy
) -> tuple[Data, list[Item]]:
    docs, report = read(rows, selection)
    counts = Counter(d.key for d in docs.values())
    keys = set(counts) | {ref.key for d in docs.values() for _, ref in d.links()}
    if len(keys) > 10000:
        raise Problem("dependency_limit", status=413)
    known = {
        k: (kind, pool)
        for k, kind, pool in await c.db.execute(
            select(Identity.key, Identity.kind, Identity.pool).where(Identity.key.in_(keys))
        )
    }
    versions: dict[str, int] = {}
    pins = set()
    for k, v in await c.db.execute(
        select(Release.key, Release.revision).where(Release.key.in_(keys))
    ):
        versions[k] = max(versions.get(k, 0), v)
        pins.add((k, v))
    staged = {}
    missing = duplicates = 0
    for i, d in docs.items():
        r = report[i]
        pool = d.pool if isinstance(d, Question) else None
        exists = d.key in known
        if counts[d.key] > 1 or exists:
            duplicates += 1
        if counts[d.key] > 1:
            r["errors"].append("Repeated key in file")
        if d.key == "canada-mock" or exists and known[d.key] != (d.kind, pool):
            r["errors"].append("Stable key belongs to another type or inventory")
        if not c.testing and (
            d.key.startswith(TEST_PREFIX)
            or (d.rights_record or "").startswith(TEST_PREFIX)
            or any(ref.key.startswith(TEST_PREFIX) for _, ref in d.links())
        ):
            r["errors"].append("Testing namespace is restricted")
        if exists and policy == "skip" and not r["errors"]:
            r["operation"] = "skip"
            continue
        if exists and policy == "create":
            r["errors"].append("Key exists. Choose skip or revise")
        expected = versions.get(d.key, 0) + 1
        if d.revision != expected:
            r["errors"].append(f"Expected revision {expected}")
        if isinstance(d, Source | Guide):
            if not d.evidence or not all(
                (d.evidence.verification_record, d.evidence.attribution, d.evidence.restrictions)
            ):
                r["warnings"].append("Verification reference or usage terms incomplete")
            if isinstance(d, Source) and d.classification not in ("administrative", "legislation"):
                r["warnings"].append("Current source classification required before publication")
            if isinstance(d, Guide) and not d.category:
                r["warnings"].append("Guide category required before publication")
        if d.reuse == "pending" or not d.rights_record:
            r["warnings"].append("Rights evidence pending")
        if not d.verified_on or d.verified_on > today_utc():
            r["warnings"].append("Verification pending")
        if d.review_due <= today_utc() or d.effective_until and d.effective_until <= today_utc():
            r["warnings"].append("Review or effective period expired")
        if not r["errors"]:
            staged[d.key] = i
            r["operation"] = "revise" if exists else "create"
    graph: dict[str, set[str]] = {}
    for key, i in staged.items():
        graph[key] = set()
        for kind, ref in docs[i].links():
            j = staged.get(ref.key)
            if j is not None and docs[j].identity == ref.identity and docs[j].kind == kind:
                graph[key].add(ref.key)
            elif ref.identity not in pins or known[ref.key][0] != kind:
                missing += 1
                report[i]["errors"].append(f"Missing {kind} {ref.key} r{ref.revision}")
    ordered: list[Item] = []
    try:
        ordered = [docs[staged[k]] for k in TopologicalSorter(graph).static_order()]
        await c.validate_graph(ordered)
    except (CycleError, Problem) as exc:
        cycle = exc.args[1] if isinstance(exc, CycleError) else [exc.key]
        targets = [staged[k] for k in cycle if k in staged]
        for i in targets or [i for i, d in docs.items() if d.kind == "concept"]:
            report[i]["errors"].append("Cyclic dependency")
    for result in report:
        if result["errors"]:
            result["operation"] = "invalid"
    ops = Counter(r["operation"] for r in report)
    return dict(
        total=len(rows),
        valid=len(rows) - ops["invalid"],
        invalid=ops["invalid"],
        duplicates=duplicates,
        creations=ops["create"],
        revisions=ops["revise"],
        skipped=ops["skip"],
        missing=missing,
        warnings=sum(len(r["warnings"]) for r in report),
        records=report,
    ), ordered


def receipt(event: ImportEvent) -> Data:
    return dict(
        id=str(event.import_id),
        actor=str(event.actor),
        at=event.at.isoformat(),
        request_id=event.request_id.hex,
        checksum=event.checksum,
        schema_version=event.schema_version,
        content_type=event.content_type,
        policy=event.policy,
        file_format=event.file_format,
        outcome=event.outcome,
        **event.result,
    )


async def history(c: Catalog, actor: Actor, offset: int) -> Data:
    require(actor, "content:write")
    events = (
        await c.db.scalars(
            select(ImportEvent)
            .where(ImportEvent.actor == actor.profile.id)
            .order_by(ImportEvent.at.desc(), ImportEvent.import_id)
            .offset(offset)
            .limit(21)
        )
    ).all()
    return dict(items=[receipt(e) for e in events[:20]], more=len(events) > 20)


async def run(
    c: Catalog,
    actor: Actor,
    raw: bytes,
    fmt: Format,
    selection: Selection,
    policy: Policy,
    confirmation: UUID | None,
) -> Data:
    require(actor, "content:write")
    checksum = sha256(raw).hexdigest()
    rows = decode(raw, fmt)
    await c.serialize_writes()
    now = datetime.now(UTC)
    snapshot = int(await c.db.scalar(select(func.max(Audit.id))) or 0)
    config = dict(
        actor=actor.profile.id,
        checksum=checksum,
        content_type=selection,
        policy=policy,
        file_format=fmt,
        schema_version=1,
    )
    uid = confirmation or uuid4()

    async def record(outcome: str, summary: Data) -> Data:
        event = ImportEvent(
            import_id=uid,
            final=confirmation is not None,
            at=now,
            request_id=c.request_id,
            outcome=outcome,
            snapshot=snapshot,
            result=summary,
            **config,
        )
        c.db.add(event)
        await c.db.flush()
        return receipt(event)

    if confirmation:
        preview = await c.db.get(ImportEvent, (uid, False))
        if (
            not preview
            or any(getattr(preview, k) != v for k, v in config.items())
            or preview.outcome != "validated"
        ):
            raise Problem("confirmation_mismatch")
        prior = await c.db.get(ImportEvent, (uid, True))
        if prior:
            return receipt(prior)
        if (
            snapshot != preview.snapshot
            or now - preview.at > timedelta(minutes=15)
            or now.date() != preview.at.date()
        ):
            return await record("stale", preview.result)
    result, docs = await plan(c, rows, selection, policy)
    records = result.pop("records")
    if not confirmation:
        return dict(
            await record("invalid" if result["invalid"] else "validated", result), records=records
        )
    assert preview is not None
    if result != preview.result or result["invalid"]:
        return await record("stale", result)
    try:
        async with c.db.begin_nested():
            created = (
                await c.ingest(actor, Bundle(schema_version=1, items=tuple(docs))) if docs else []
            )
            by_key = {r["key"]: dict(r, id=str(r["id"])) for r in created}
            items = [by_key[r["key"]] for r in records if r["operation"] != "skip"]
    except Problem as exc:
        return await record("failed", dict(result, code=exc.code))
    except RuntimeError, SQLAlchemyError:
        # The savepoint has already rolled back all drafts and decision events.
        # A broken connection will also roll back the outer receipt transaction.
        return await record("failed", dict(result, code="draft_write_failed"))
    return await record("completed", dict(result, items=items))
