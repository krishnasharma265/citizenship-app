import { useState } from "react";
import { useQuery, useQueryClient, useMutation } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2 } from "lucide-react";
import { Problem } from "../../core/api";
import { Confirm, Notice } from "../../ui/shared";
import { states, label, message, action, type Access } from "../learning/model";
import { Pager } from "../learning/Parts";
import { choices, dossier, fields, issues, queue, type Detail } from "./model";
import "./review.css";
const titles: Record<string, string> = {
  approve: "Approve revision",
  publish: "Publish revision",
  correct: "Request corrections",
  comment: "Add comment",
  reject: "Reject revision",
  withdraw: "Withdraw revision",
};
function Badge({ state }: { state: string }) {
  return <span className={"badge state-" + state}>{label(state)}</span>;
}
export default function Review(access: Access) {
  const { staff, auth } = access;
  const [id, open] = useState("");
  const [filters, set] = useState<Record<string, string>>({
    state: "in_review",
  });
  const [page, go] = useState(0);
  function update(key: string, value: string) {
    const next = { ...filters };
    if (value) next[key] = value;
    else delete next[key];
    set(next);
    go(0);
  }
  const list = useQuery({
    queryKey: ["reviews", staff.session_id, filters, page],
    queryFn: ({ signal }) =>
      auth.get("admin/reviews", queue, signal, {
        ...filters,
        offset: page * 20,
      }),
    enabled: !id,
  });
  return (
    <div className="learning review author">
      {id ? (
        <Revision key={id} id={id} access={access} close={() => open("")} />
      ) : (
        <>
          <h1>Editorial review</h1>
          <p className="mb-5">
            Canada · Review in deadline order and publish approved revisions.
          </p>
          <section className="card">
            <div className="types">
              {["in_review", "approved", "published"].map((s, i) => (
                <button
                  key={s}
                  aria-pressed={filters.state === s}
                  onClick={() => update("state", s)}
                >
                  {["Pending review", "Approved", "Published"][i]}
                </button>
              ))}
            </div>
            <div className="grid md:grid-cols-2 xl:grid-cols-4 gap-3 my-4">
              <label>
                Search revisions
                <input
                  type="search"
                  placeholder="Key, title or prompt"
                  maxLength={120}
                  value={filters.search ?? ""}
                  onChange={(e) => update("search", e.target.value)}
                />
              </label>
              {Object.entries({
                kind: [
                  "source",
                  "rule",
                  "chapter",
                  "topic",
                  "concept",
                  "lesson",
                  "question",
                  "guide",
                  "specification",
                ],
                language: ["en", "fr"],
                state: states,
              }).map(([key, opts]) => (
                <label key={key}>
                  {key === "kind" ? "Content type" : label(key)}
                  <select
                    value={filters[key] ?? ""}
                    onChange={(e) => update(key, e.target.value)}
                  >
                    <option value="">All</option>
                    {opts.map((o) => (
                      <option value={o} key={o}>
                        {o === "en"
                          ? "English"
                          : o === "fr"
                            ? "French"
                            : label(o)}
                      </option>
                    ))}
                  </select>
                </label>
              ))}
            </div>
            {list.error ? (
              <Notice retry={() => void list.refetch()}>
                {message(list.error)}
              </Notice>
            ) : !list.data ? (
              <p role="status">Loading queue…</p>
            ) : (
              <>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Type</th>
                        <th>Revision</th>
                        <th>Status</th>
                        <th>Review due</th>
                      </tr>
                    </thead>
                    <tbody>
                      {list.data.items.map((r) => (
                        <tr key={r.id}>
                          <td>{label(r.kind)}</td>
                          <td>
                            <button
                              className="title-link"
                              onClick={() => open(r.id)}
                            >
                              {r.key} · r{r.revision}
                            </button>
                          </td>
                          <td>
                            <Badge state={r.state} />
                          </td>
                          <td>{r.due}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {!list.data.items.length && (
                  <p className="my-5">No matching revisions.</p>
                )}
                <Pager page={page} go={go} more={list.data.more} />
              </>
            )}
          </section>
        </>
      )}
    </div>
  );
}
export function Comparison({
  doc,
  old,
}: {
  doc: Detail["document"];
  old?: Detail["previous"];
}) {
  const current = fields(doc),
    before = old ? fields(old) : {};
  const keys = [
    ...new Set(
      [...Object.keys(current), ...Object.keys(before)].map((k) =>
        k.replace(/\.(en|fr)$/, ""),
      ),
    ),
  ];
  return (
    <div className="my-4">
      {keys.map((k) => {
        const pair = k + ".en" in current || k + ".en" in before;
        const row = (map: Record<string, string>) =>
          pair ? (
            <div className="grid md:grid-cols-2 gap-3">
              <span lang="en">
                <b>EN</b> {map[k + ".en"] ?? "—"}
              </span>
              <span lang="fr">
                <b>FR</b> {map[k + ".fr"] ?? "—"}
              </span>
            </div>
          ) : (
            <span>{map[k] ?? "—"}</span>
          );
        const changed =
          old &&
          (pair
            ? [".en", ".fr"].some((f) => current[k + f] !== before[k + f])
            : current[k] !== before[k]);
        return (
          <div key={k} className="compare">
            <strong>
              {label(k.replaceAll("_", " ").replaceAll(".", " / "))}
            </strong>
            {changed && <div className="previous">Previous {row(before)}</div>}
            {row(current)}
          </div>
        );
      })}
    </div>
  );
}
export function Revision({
  id,
  access,
  close,
}: {
  id: string;
  access: Access;
  close: () => void;
}) {
  const { staff, auth } = access;
  const result = useQuery({
    queryKey: ["reviews", staff.session_id, id],
    queryFn: ({ signal }) => auth.get("admin/reviews/" + id, dossier, signal),
  });
  const d = result.data;
  return (
    <>
      <button onClick={close} className="mb-4">
        <ArrowLeft size={16} />
        Back to queue
      </button>
      {result.error ? (
        <Notice retry={() => void result.refetch()}>
          {message(result.error)}
        </Notice>
      ) : !d ? (
        <p role="status">Loading revision…</p>
      ) : (
        <>
          <div className="row flex-wrap">
            <h1>
              {String(d.document.key)} · r{String(d.document.revision)}
            </h1>
            <Badge state={d.state} />
          </div>
          <p>Author {d.author}</p>
          {d.reviewer && <p>Reviewer {d.reviewer}</p>}
          <div className="grid xl:grid-cols-3 gap-4 mt-5 items-start">
            <div className="xl:col-span-2 min-w-0">
              <section className="card">
                <h2>Revision comparison</h2>
                <p>
                  {d.previous
                    ? "Changed fields include the previous value."
                    : "First revision"}
                </p>
                <Comparison doc={d.document} old={d.previous} />
              </section>
              <section className="card mt-4">
                <h2>Sources and dependencies</h2>
                {!d.links.length && <p>No linked revisions.</p>}
                {d.links.map((l) => (
                  <details key={l.id} className="compare">
                    <summary>
                      {l.key} · r{l.revision} ·{" "}
                      {l.visible ? "Available" : "Unavailable"}
                    </summary>
                    {l.source ? (
                      <Comparison doc={l.source} />
                    ) : (
                      <p>Inspect this exact key and revision in the queue.</p>
                    )}
                  </details>
                ))}
              </section>
            </div>
            <div className="min-w-0">
              <section className="card">
                <h2>Publication readiness</h2>
                <ul className="my-3">
                  {[
                    [
                      "Rights record",
                      !d.blockers.includes("missing_license") &&
                        !d.blockers.includes("missing_usage_terms"),
                    ],
                    [
                      "Verification current",
                      !d.blockers.includes("verification_outdated") &&
                        !d.blockers.includes("missing_verification_record"),
                    ],
                    [
                      "Effective dates",
                      !d.blockers.includes("outside_effective_dates"),
                    ],
                    [
                      "Pinned dependencies",
                      !d.blockers.includes("unavailable_dependency") &&
                        !d.blockers.includes("source_reverification_required"),
                    ],
                    [
                      "Latest revision",
                      !d.blockers.includes("obsolete_revision"),
                    ],
                    [
                      "Independent approval",
                      [
                        "approved",
                        "published",
                        "superseded",
                        "withdrawn",
                      ].includes(d.state) && !!d.reviewer,
                    ],
                  ].map(([item, ok]) => (
                    <li key={String(item)} className="row">
                      <span>{item}</span>
                      <b>{ok ? "Pass" : "Required"}</b>
                    </li>
                  ))}
                </ul>
                {d.blockers.length ? (
                  d.blockers.map((b) => (
                    <p key={b} className="my-2">
                      {issues[b] ?? label(b)}
                    </p>
                  ))
                ) : (
                  <p className="feedback">
                    <CheckCircle2 size={16} /> Dates, rights metadata and
                    dependencies pass automated checks.
                  </p>
                )}
                <p>
                  Check source accuracy, licensing scope and bilingual
                  equivalence. Publication replaces the current revision and may
                  hide dependent content.
                </p>
                {staff.permissions.includes("content:approve") ? (
                  <Decision key={d.version} d={d} access={access} />
                ) : (
                  <p className="my-4">
                    Read-only · Reviewer permission required.
                  </p>
                )}
              </section>
              <section className="card mt-4">
                <h2>Decision history</h2>
                {d.history.map((h, i) => (
                  <div key={i} className="compare">
                    <strong>
                      {label(h.action)} · {h.outcome && label(h.outcome)}
                    </strong>
                    <small>
                      {new Date(h.at).toLocaleString()} · {h.actor}
                    </small>
                    <p>{h.reason.replaceAll("_", " ")}</p>
                    {h.bilingual && <p>English and French verified</p>}
                    {h.comment && <p>{h.comment}</p>}
                  </div>
                ))}
              </section>
            </div>
          </div>
        </>
      )}
    </>
  );
}
function Decision({ d, access }: { d: Detail; access: Access }) {
  const cache = useQueryClient();
  const [note, write] = useState(""),
    [check, verify] = useState(false),
    [command, ask] = useState("");
  const send = useMutation({
    mutationFn: (cmd: string) =>
      access.auth.post("admin/content/" + d.id + "/actions", action, {
        version: d.version,
        action: cmd,
        bilingual: cmd === "approve" && check,
        reason: cmd === "withdraw" ? "withdrawal" : cmd,
        comment: note.trim(),
      }),
    onSuccess: async () => {
      await cache.invalidateQueries({
        predicate: (q) =>
          ["reviews", "learning", "bank", "legal"].includes(
            String(q.queryKey[0]),
          ),
      });
    },
  });
  const options = choices(d, access.staff.user_id);
  if (!options.length)
    return (
      <p className="my-3">
        {d.author === access.staff.user_id
          ? "Independent review required."
          : "No decisions available in this state."}
      </p>
    );
  return (
    <div className="my-4">
      {options.includes("approve") && (
        <label className="flex gap-2 items-start">
          <input
            type="checkbox"
            checked={check}
            onChange={(e) => verify(e.target.checked)}
          />
          I verified English and French, source evidence, rights, attribution
          and usage restrictions for this revision.
        </label>
      )}
      <label>
        Decision note
        <textarea
          rows={3}
          maxLength={1000}
          value={note}
          onChange={(e) => write(e.target.value)}
          placeholder="Give a reason. Omit private data and answer keys."
        />
      </label>
      {/[<>]/.test(note) && (
        <Notice>Use plain text without angle brackets.</Notice>
      )}
      {send.error && (
        <Notice
          retry={() => void cache.invalidateQueries({ queryKey: ["reviews"] })}
        >
          {(send.error instanceof Problem && issues[send.error.code ?? ""]) ||
            message(send.error)}
        </Notice>
      )}
      <div className="flex flex-wrap gap-2 mt-3">
        {options.map((o) => (
          <button
            key={o}
            className={["publish", "approve"].includes(o) ? "primary" : ""}
            disabled={
              send.isPending ||
              !note.trim() ||
              /[<>]/.test(note) ||
              (o === "approve" && !check)
            }
            onClick={() => ask(o)}
          >
            {titles[o]}
          </button>
        ))}
      </div>
      {command && (
        <Confirm
          title={titles[command] + "?"}
          detail={
            String(d.document.key) +
            " · r" +
            String(d.document.revision) +
            " · " +
            (
              {
                reject: "This ends review of this revision.",
                comment: "This note will remain in the review history.",
                publish:
                  "This changes learner visibility and supersedes the current publication.",
                approve: "This moves the revision to the approved queue.",
                withdraw:
                  "This hides dependent content and may invalidate active attempts.",
                correct: "The author must create a new revision.",
              } as Record<string, string>
            )[command]
          }
          action={titles[command]}
          close={() => ask("")}
          confirm={() => {
            ask("");
            send.mutate(command);
          }}
        />
      )}
    </div>
  );
}
