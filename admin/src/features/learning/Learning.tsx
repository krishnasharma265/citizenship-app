import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Archive,
  ArrowLeft,
  ChevronRight,
  FilePlus2,
  Plus,
  Search,
  Send,
} from "lucide-react";
import { Confirm, Notice } from "../../ui/shared";
import {
  type Kind,
  type Access,
  type Draft,
  type Row,
  label,
  blank,
  detail,
  kinds,
  states,
  message,
  action,
  name,
} from "./model";
import { Editor } from "./Editor";
import { ChapterPin, Pager, Preview, Status, useIndex } from "./Parts";
import "./learning.css";
type Selection = { id: string; key: string; kind: Kind; revision: number };
export function Learning(access: Access) {
  const [kind, setKind] = useState<Kind>("chapter"),
    [q, setQ] = useState(""),
    [state, setState] = useState(""),
    [page, go] = useState(0);
  const [selection, select] = useState<Selection>(),
    [draft, edit] = useState<Draft>(),
    [notice, tell] = useState("");
  const canWrite = access.staff.permissions.includes("content:write");
  const cache = useQueryClient();
  const { data, error, refetch, isFetching } = useIndex(
    access,
    kind,
    { search: q, state: state || undefined },
    page,
  );
  function changed(msg: string) {
    tell(msg);
    void cache.invalidateQueries({ queryKey: ["learning"] });
  }
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [draft, selection]);
  if (draft)
    return (
      <div className="learning">
        <Editor
          access={access}
          initial={draft}
          close={() => edit(undefined)}
          saved={(id, key) => {
            select({ id, key, kind, revision: draft.revision });
            edit(undefined);
            changed("Draft saved. Review the revision before submission.");
          }}
        />
      </div>
    );
  return (
    <div className="learning">
      {notice && (
        <div className="feedback row" role="status">
          {notice}
          <button onClick={() => tell("")}>Dismiss</button>
        </div>
      )}
      {selection ? (
        <Revision
          key={selection.id}
          access={access}
          selection={selection}
          changed={changed}
          select={(s) => {
            tell("");
            select(s);
          }}
          edit={edit}
        />
      ) : (
        <>
          <div className="row flex-wrap mb-6">
            <div>
              <h1>Learning content</h1>
              <p>Manage bilingual revisions and their references.</p>
            </div>
            {canWrite && (
              <button className="primary" onClick={() => edit(blank(kind))}>
                <Plus size={17} />
                New {kind}
              </button>
            )}
          </div>
          <div className="card">
            <div className="types" role="group" aria-label="Content type">
              {kinds.map((k) => (
                <button
                  key={k}
                  aria-pressed={kind === k}
                  onClick={() => {
                    setKind(k);
                    setQ("");
                    setState("");
                    go(0);
                  }}
                >
                  {label(k)}s
                </button>
              ))}
            </div>
            <div className="tools">
              <label className="relative grow">
                <Search className="absolute left-3 top-3" size={17} />
                <input
                  type="search"
                  maxLength={120}
                  placeholder="Search titles or key"
                  aria-label="Search titles or key"
                  value={q}
                  onChange={(e) => {
                    setQ(e.target.value);
                    go(0);
                  }}
                />
              </label>
              <select
                aria-label="Revision status"
                value={state}
                onChange={(e) => {
                  setState(e.target.value);
                  go(0);
                }}
              >
                <option value="">All statuses</option>
                {states.map((s) => (
                  <option key={s} value={s}>
                    {label(s)}
                  </option>
                ))}
              </select>
            </div>
            {error ? (
              <Notice retry={() => refetch()}>Unable to load content.</Notice>
            ) : !data ? (
              <p role="status">Loading revisions…</p>
            ) : (
              <>
                {data.items.length ? (
                  <div
                    className="table-wrap"
                    tabIndex={0}
                    role="region"
                    aria-label="Content results"
                  >
                    <table
                      aria-busy={isFetching}
                      aria-label={label(kind) + " revisions"}
                    >
                      <thead>
                        <tr>
                          <th>Order</th>
                          <th>English / French</th>
                          <th>Status</th>
                          <th>Review due</th>
                          <th>Revision</th>
                        </tr>
                      </thead>
                      <tbody>
                        {data.items.map((row) => (
                          <tr key={row.id}>
                            <td>{row.position}</td>
                            <td>
                              <button
                                className="title-link"
                                onClick={() =>
                                  select({
                                    id: row.id,
                                    key: row.key,
                                    kind,
                                    revision: row.revision,
                                  })
                                }
                              >
                                {row.title.en}
                              </button>
                              <div lang="fr">{row.title.fr}</div>
                              <small>{row.key}</small>
                            </td>
                            <td>
                              <Status row={row} />
                            </td>
                            <td>{row.review_due}</td>
                            <td>
                              <button
                                aria-label={"Open " + name(row)}
                                onClick={() =>
                                  select({
                                    id: row.id,
                                    key: row.key,
                                    kind,
                                    revision: row.revision,
                                  })
                                }
                              >
                                r{row.revision}
                                <ChevronRight size={16} />
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p role="status" className="text-center py-10">
                    No matching {kind} revisions.
                  </p>
                )}
                <Pager page={page} more={data.more} go={go} />
              </>
            )}
          </div>
        </>
      )}
    </div>
  );
}

function Revision({
  selection,
  access,
  select,
  edit,
  changed,
}: {
  selection: Selection;
  access: Access;
  select: (s?: Selection) => void;
  edit: (d: Draft) => void;
  changed: (msg: string) => void;
}) {
  const { auth, staff } = access;
  const { id, kind, key } = selection;
  const [page, go] = useState(0),
    [confirm, ask] = useState(false);
  const record = useIndex(
    access,
    kind,
    { key, revision: selection.revision },
    0,
    1,
  );
  const history = useIndex(access, kind, { key }, page, 8);
  const entry = useQuery({
    queryKey: ["learning", staff.session_id, "revision", id],
    queryFn: ({ signal }) => auth.get("admin/content/" + id, detail, signal),
  });
  const canWrite = staff.permissions.includes("content:write");
  const [reason, explain] = useState("");
  const withdraw = staff.permissions.includes("content:approve");
  const decision = useMutation({
    mutationFn: (version: number) =>
      auth.post("admin/content/" + id + "/actions", action, {
        version,
        action: withdraw ? "withdraw" : "submit",
        comment: withdraw ? reason.trim() : undefined,
        reason: withdraw ? "archive_learning" : "ready_for_review",
      }),
    onSuccess: () =>
      changed(
        withdraw ? "Revision withdrawn." : "Submitted for independent review.",
      ),
  });
  const back = (
    <button className="mb-5" onClick={() => select()}>
      <ArrowLeft size={16} />
      Back to {kind}s
    </button>
  );
  if (entry.error || history.error || record.error)
    return (
      <>
        {back}
        <Notice
          retry={() => {
            void entry.refetch();
            void record.refetch();
            void history.refetch();
          }}
        >
          Unable to load this revision.
        </Notice>
      </>
    );
  if (!entry.data || !history.data || !record.data)
    return (
      <>
        {back}
        <p role="status">Loading revision…</p>
      </>
    );
  const { document: d, version, author, state } = entry.data;
  const current = record.data.items.find((r) => r.id === id);
  const latest = current?.latest ?? 0;
  const submit =
    canWrite &&
    state === "draft" &&
    author === staff.user_id &&
    latest === d.revision;
  const archive = withdraw && (state === "published" || state === "expired");
  const actionLabel = archive ? "Withdraw revision" : "Submit for review";
  const revise = () =>
    edit({
      ...d,
      revision: latest + 1,
      reuse: "pending",
      rights_record: null,
      verified_on: null,
    });
  return (
    <>
      {back}
      <div className="row flex-wrap mb-4">
        <div>
          <h2>
            {label(kind)} · r{d.revision}
          </h2>
          <p>
            {label(state)}
            {current?.visible
              ? " · Visible to learners"
              : " · Not visible to learners"}
          </p>
        </div>
        <div className="flex gap-2 flex-wrap">
          {canWrite && latest === d.revision && (
            <button onClick={revise}>
              <FilePlus2 size={17} />
              {state === "draft" ? "Edit draft" : "New revision"}
            </button>
          )}
          {archive && (
            <label>
              Withdrawal reason
              <input
                maxLength={1000}
                value={reason}
                onChange={(e) => explain(e.target.value)}
              />
            </label>
          )}
          {(submit || archive) && (
            <button
              className="primary"
              disabled={
                (archive && !reason.trim()) ||
                decision.isPending ||
                !current ||
                current.version !== version
              }
              onClick={() => ask(true)}
            >
              {archive ? <Archive size={17} /> : <Send size={17} />}
              {actionLabel}
            </button>
          )}
        </div>
      </div>
      {decision.error && (
        <Notice
          retry={() => {
            decision.reset();
            void entry.refetch();
            void record.refetch();
            void history.refetch();
          }}
        >
          {message(decision.error)}
        </Notice>
      )}
      <Preview d={d} />
      {d.topic && <ChapterPin access={access} topic={d.topic} />}
      <section className="card mt-4">
        <h2>Revision history</h2>
        <p>Every version retains its original content and links.</p>
        {history.data.items.map((r: Row) => (
          <button
            key={r.id}
            className="history"
            aria-current={id === r.id}
            onClick={() =>
              select({ id: r.id, key, kind, revision: r.revision })
            }
          >
            <span>
              r{r.revision} · {r.title.en}
            </span>
            <Status row={r} />
          </button>
        ))}
        <Pager page={page} more={history.data.more} go={go} />
      </section>
      {confirm && (
        <Confirm
          title={actionLabel + "?"}
          action={actionLabel}
          detail={
            archive
              ? "This hides " +
                name(d) +
                " and all material that depends on it. Direct references: " +
                current?.dependents +
                ". Historical records are retained."
              : "Send " +
                name(d) +
                " to a different reviewer. This does not publish the content."
          }
          close={() => ask(false)}
          confirm={() => {
            ask(false);
            decision.mutate(version);
          }}
        />
      )}
    </>
  );
}
