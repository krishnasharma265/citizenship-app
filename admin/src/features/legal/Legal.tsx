import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Confirm, Notice } from "../../ui/shared";
import {
  type Access,
  name,
  states,
  label,
  message,
  action,
} from "../learning/model";
import { Pager } from "../learning/Parts";
import { Revision } from "../review/Review";
import { dossier } from "../review/model";
import {
  legalIndex,
  kinds,
  impact,
  document,
  revise,
  classes,
  categories,
  fresh,
  type Kind,
  type Draft,
} from "./model";
import Editor from "./Editor";
function Associations({ id, access }: { id: string; access: Access }) {
  const [page, go] = useState(0),
    [affected, set] = useState(false);
  const result = useQuery({
    queryKey: ["legal", access.staff.session_id, id, affected, page],
    queryFn: ({ signal }) =>
      access.auth.get("admin/legal/" + id + "/impact", impact, signal, {
        affected: String(affected),
        offset: page * 20,
      }),
  });
  return (
    <section className="card mb-4">
      <div className="row flex-wrap">
        <h2>Associated content</h2>
        <button
          aria-pressed={affected}
          onClick={() => {
            go(0);
            set(!affected);
          }}
        >
          Affected publications only
        </button>
      </div>
      <p>
        Includes indirect dependencies. Hidden publications may have more than
        one unavailable dependency.
      </p>
      {result.error ? (
        <Notice retry={() => void result.refetch()}>
          {message(result.error)}
        </Notice>
      ) : !result.data ? (
        <p>Loading associations…</p>
      ) : (
        <>
          {!result.data.items.length && <p>No matching dependencies.</p>}
          {result.data.items.map((r) => (
            <div key={r.id} className="compare">
              {label(r.kind)} · {name(r)} · {label(r.state)} ·{" "}
              {r.visible ? "Visible" : "Hidden"}
            </div>
          ))}
          <Pager page={page} more={result.data.more} go={go} />
        </>
      )}
    </section>
  );
}
export default function Legal(access: Access) {
  const { auth, staff } = access;
  const canWrite = staff.permissions.includes("content:write");
  const cache = useQueryClient();
  const [kind, choose] = useState<Kind>("source"),
    [filters, set] = useState<Record<string, string>>({}),
    [page, go] = useState(0),
    [id, open] = useState(""),
    [draft, edit] = useState<Draft>(),
    [confirm, ask] = useState(false);
  const list = useQuery({
    queryKey: ["legal", staff.session_id, kind, filters, page],
    queryFn: ({ signal }) =>
      auth.get("admin/legal", legalIndex, signal, {
        ...filters,
        kind,
        offset: page * 20,
      }),
    enabled: !id && !draft,
  });
  const detail = useQuery({
    queryKey: ["reviews", staff.session_id, id],
    queryFn: ({ signal }) => auth.get("admin/reviews/" + id, dossier, signal),
    enabled: !!id,
  });
  const d = detail.data;
  const parsed = document.safeParse(d?.document);
  const doc = parsed.data;
  const changed = () =>
    cache.invalidateQueries({
      predicate: (q) =>
        ["legal", "reviews", "learning"].includes(String(q.queryKey[0])),
    });
  const send = useMutation({
    mutationFn: (version: number) =>
      auth.post("admin/content/" + id + "/actions", action, {
        version,
        action: "submit",
        reason: "ready_for_review",
      }),
    onSuccess: changed,
  });
  function reset(f: Record<string, string>) {
    set(f);
    go(0);
    open("");
    send.reset();
  }
  function update(k: string, v: string) {
    const f = { ...filters };
    if (v) f[k] = v;
    else delete f[k];
    reset(f);
  }
  if (draft)
    return (
      <div className="review learning">
        <Editor
          initial={draft}
          access={access}
          close={() => edit(undefined)}
          saved={(rid) => {
            void changed();
            edit(undefined);
            open(rid);
          }}
        />
      </div>
    );
  if (id)
    return (
      <div className="learning review author">
        {doc && d && (
          <div className="flex gap-3 flex-wrap mb-4">
            <button onClick={() => reset({ key: doc.key })}>
              Revision history
            </button>
            {canWrite && !d.blockers.includes("obsolete_revision") && (
              <>
                <button onClick={() => edit(revise(doc))}>
                  {d.state === "draft" ? "Edit draft" : "New revision"}
                </button>
                {d.author === staff.user_id && d.state === "draft" && (
                  <button
                    disabled={send.isPending}
                    className="primary"
                    onClick={() => ask(true)}
                  >
                    Submit for review
                  </button>
                )}
              </>
            )}
            {confirm && (
              <Confirm
                title="Submit for review?"
                action="Submit"
                detail={name(doc) + " will be sent for independent review."}
                close={() => ask(false)}
                confirm={() => {
                  ask(false);
                  send.mutate(d.version);
                }}
              />
            )}
          </div>
        )}
        {d && !doc && (
          <Notice>Unable to read this document. Editing is disabled.</Notice>
        )}
        {send.error && (
          <Notice retry={() => void detail.refetch()}>
            {message(send.error)}
          </Notice>
        )}
        {kind === "source" && <Associations id={id} access={access} />}
        <Revision
          key={id}
          id={id}
          access={access}
          close={() => {
            send.reset();
            open("");
          }}
        />
      </div>
    );
  return (
    <div className="learning review author">
      <div className="row flex-wrap mb-4">
        <div>
          <h1>Legal content and sources</h1>
          <p>
            Canada · Educational guidance only. Verify every revision
            independently.
          </p>
        </div>
        {canWrite && (
          <button className="primary" onClick={() => edit(fresh(kind))}>
            New {kind}
          </button>
        )}
      </div>
      <section className="card">
        <div className="types">
          {(Object.keys(kinds) as Kind[]).map((k) => (
            <button
              key={k}
              aria-pressed={kind === k}
              onClick={() => {
                choose(k);
                reset({});
              }}
            >
              {kinds[k]}
            </button>
          ))}
        </div>
        {filters.key && (
          <p className="my-3">
            Revision history · {filters.key}{" "}
            <button onClick={() => reset({})}>Clear history filter</button>
          </p>
        )}
        <div className="grid md:grid-cols-2 xl:grid-cols-4 gap-3 my-4">
          <label>
            Search records
            <input
              type="search"
              maxLength={120}
              value={filters.search ?? ""}
              onChange={(e) => update("search", e.target.value)}
            />
          </label>
          {Object.entries({
            state: states,
            status: [
              "due",
              "verified",
              "unverified",
              "expired",
              "withdrawn",
              "superseded",
              "affected",
            ],
            classification:
              kind === "source" ? classes : kind === "guide" ? categories : [],
          }).map(
            ([k, options]) =>
              options.length > 0 && (
                <label key={k}>
                  {k === "status"
                    ? "Verification"
                    : k === "classification" && kind === "guide"
                      ? "Category"
                      : label(k)}
                  <select
                    value={filters[k] ?? ""}
                    onChange={(e) => update(k, e.target.value)}
                  >
                    <option value="">All</option>
                    {options.map((v) => (
                      <option value={v} key={v}>
                        {v === "due" ? "Needs reverification" : label(v)}
                      </option>
                    ))}
                  </select>
                </label>
              ),
          )}
        </div>
        {filters.status === "due" && (
          <p>
            Approved and published records with missing evidence, hidden
            publications or deadlines within 30 days, including overdue items.
          </p>
        )}
        {list.error ? (
          <Notice retry={() => void list.refetch()}>
            {message(list.error)}
          </Notice>
        ) : !list.data ? (
          <p role="status">Loading records…</p>
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Revision</th>
                    <th>English / French</th>
                    <th>Publication</th>
                    <th>Verification</th>
                    <th>Review due</th>
                  </tr>
                </thead>
                <tbody>
                  {list.data.items.map((r) => (
                    <tr key={r.id}>
                      <td>
                        <button
                          className="title-link"
                          onClick={() => open(r.id)}
                        >
                          {name(r)}
                        </button>
                        {r.classification && <p>{label(r.classification)}</p>}
                      </td>
                      <td>
                        {r.title.en}
                        <p lang="fr">{r.title.fr}</p>
                      </td>
                      <td>
                        <span className={"badge state-" + r.state}>
                          {label(r.state)}
                        </span>
                      </td>
                      <td>
                        <span
                          className={
                            "badge state-" +
                            (r.status === "verified"
                              ? "approved"
                              : r.status === "unverified"
                                ? "in_review"
                                : "rejected")
                          }
                        >
                          {label(r.status)}
                        </span>
                      </td>
                      <td>{r.due}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!list.data.items.length && <p>No matching records.</p>}
            <Pager page={page} more={list.data.more} go={go} />
          </>
        )}
      </section>
    </div>
  );
}
