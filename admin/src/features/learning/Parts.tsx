import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, X, Plus } from "lucide-react";
import { Notice } from "../../ui/shared";
import {
  type Pin,
  type Access,
  type Kind,
  type Draft,
  type Row,
  name,
  ref,
  index,
  label,
} from "./model";

export function useIndex(
  { auth, staff }: Access,
  kind: Kind | "source",
  filters: { search?: string; state?: string; key?: string; revision?: number },
  page: number,
  size = 10,
) {
  const [term, setTerm] = useState(filters.search);
  useEffect(() => {
    const id = setTimeout(() => setTerm(filters.search), 250);
    return () => clearTimeout(id);
  }, [filters.search]);
  const params = {
    kind,
    ...filters,
    search: term,
    offset: page * size,
    limit: size,
  };
  return useQuery({
    queryKey: ["learning", staff.session_id, params],
    queryFn: ({ signal }) => auth.get("admin/learning", index, signal, params),
  });
}
export function Pager({
  page,
  more,
  go,
}: {
  page: number;
  more: boolean;
  go: (page: number) => void;
}) {
  return (
    <div className="flex items-center gap-3 justify-end mt-3">
      <button
        type="button"
        aria-label="Previous page"
        disabled={!page}
        onClick={() => go(page - 1)}
      >
        <ChevronLeft size={16} />
      </button>
      <span>Page {page + 1}</span>
      <button
        type="button"
        aria-label="Next page"
        disabled={!more}
        onClick={() => go(page + 1)}
      >
        <ChevronRight size={16} />
      </button>
    </div>
  );
}
export function Status({ row }: { row: Pick<Row, "state" | "visible"> }) {
  return (
    <span className={"badge state-" + row.state}>
      {label(row.state)}
      {row.state === "published" && !row.visible ? " · Hidden" : ""}
    </span>
  );
}
export function Picker({
  access,
  kind,
  title,
  value,
  change,
  max,
  exclude,
}: {
  access: Access;
  kind: Kind | "source";
  title: string;
  value: Pin[];
  change: (pins: Pin[]) => void;
  max: number;
  exclude?: string;
}) {
  const [open, setOpen] = useState(false);
  return (
    <fieldset className="pin">
      <legend>{title}</legend>
      <div className="flex gap-2 flex-wrap">
        {value.map((p) => (
          <button
            key={p.key}
            type="button"
            aria-label={"Remove " + name(p)}
            onClick={() => change(value.filter((v) => v.key !== p.key))}
          >
            {name(p)}
            <X size={15} />
          </button>
        ))}
        <button
          type="button"
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          <Plus size={16} />
          {open ? "Close picker" : "Choose " + kind}
        </button>
      </div>
      {open && (
        <Options
          access={access}
          kind={kind}
          exclude={exclude}
          choose={(p) => {
            const rest = max === 1 ? [] : value.filter((v) => v.key !== p.key);
            if (rest.length < max) {
              change([...rest, p]);
              setOpen(false);
            }
          }}
        />
      )}
      {value.length >= max && max > 1 && (
        <small>Limit reached. Remove a selection to add a different key.</small>
      )}
    </fieldset>
  );
}
function Options({
  access,
  kind,
  choose,
  exclude,
}: {
  access: Access;
  kind: Kind | "source";
  choose: (p: Pin) => void;
  exclude?: string;
}) {
  const [q, set] = useState(""),
    [page, go] = useState(0);
  const { data, error, refetch } = useIndex(
    access,
    kind,
    { search: q },
    page,
    5,
  );
  return (
    <div className="options">
      <input
        type="search"
        aria-label={"Find " + kind}
        placeholder="Find by title or key"
        maxLength={120}
        value={q}
        onKeyDown={(e) => {
          if (e.key === "Enter") e.preventDefault();
        }}
        onChange={(e) => {
          set(e.target.value);
          go(0);
        }}
      />
      {error ? (
        <Notice retry={() => refetch()}>Could not load revisions.</Notice>
      ) : !data ? (
        <p role="status">Loading…</p>
      ) : (
        <>
          {!data.items.length && (
            <p>
              No matching revisions.{" "}
              {kind === "source"
                ? "Import sources through the editorial workflow first."
                : ""}
            </p>
          )}
          {data.items.map((r) => (
            <button
              type="button"
              key={r.id}
              disabled={
                r.key === exclude ||
                ["withdrawn", "superseded", "rejected"].includes(r.state) ||
                (r.state === "published" && !r.visible)
              }
              onClick={() => choose(ref(r))}
            >
              <span>
                {r.title.en} · {r.title.fr}
                <small className="block">
                  {name(r)}
                  {r.chapter && " / " + name(r.chapter)}
                  {r.topic && " / " + name(r.topic)}
                </small>
              </span>
              <Status row={r} />
            </button>
          ))}
          <Pager page={page} more={data.more} go={go} />
        </>
      )}
    </div>
  );
}
export function Preview({ d }: { d: Draft }) {
  return (
    <section className="preview card">
      <h2>Revision preview</h2>
      <p>
        {name(d)} · Position {d.position}
      </p>
      <div className="languages">
        {(["en", "fr"] as const).map((l) => (
          <article lang={l} key={l}>
            <small>{l === "en" ? "English" : "Français"}</small>
            <h3>{d.title[l]}</h3>
            <p className="whitespace-pre-wrap">
              {d.body?.[l] ?? d.description?.[l]}
            </p>
          </article>
        ))}
      </div>
      {d.chapter && <p>Chapter · {name(d.chapter)}</p>}
      {d.topic && <p>Topic · {name(d.topic)}</p>}
      {d.prerequisites?.length ? (
        <p>Prerequisites · {d.prerequisites.map(name).join(", ")}</p>
      ) : null}
      {d.concepts && <p>Concepts · {d.concepts.map(name).join(", ")}</p>}
      <p>Sources · {d.sources.map(name).join(", ")}</p>
      <p>
        Review due {d.review_due} · Verified {d.verified_on ?? "—"} · Rights{" "}
        {d.reuse} {d.rights_record}
      </p>
      <p>
        Effective from {d.effective_from ?? "—"} until{" "}
        {d.effective_until ?? "—"}
      </p>
    </section>
  );
}
export function ChapterPin({ access, topic }: { access: Access; topic: Pin }) {
  const { data, error } = useIndex(access, "topic", topic, 0, 1);
  const chapter = data?.items[0]?.chapter;
  return (
    <p>
      Chapter via topic ·{" "}
      {chapter
        ? name(chapter)
        : error || data
          ? "Unable to resolve chapter"
          : "Loading…"}
    </p>
  );
}
