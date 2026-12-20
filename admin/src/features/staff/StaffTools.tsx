import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Download, RefreshCw } from "lucide-react";
import { Confirm, Notice } from "../../ui/shared";
import { type Access } from "../learning/model";
import { Pager } from "../learning/Parts";
import {
  directory,
  detail,
  decision,
  analytics,
  events,
  exported,
  roles,
  staffRoles,
  statuses,
  readable,
  display,
  stamp,
  message,
  range,
} from "./model";
import "./staff.css";
type Filters = Record<string, string>;
function Options({ values }: { values: string[] }) {
  return (
    <>
      {values.map((v) => (
        <option key={v} value={v}>
          {readable(v)}
        </option>
      ))}
    </>
  );
}
function Reason({
  value,
  set,
  report = false,
}: {
  value: string;
  set: (s: string) => void;
  report?: boolean;
}) {
  return (
    <label>
      {report ? "Export purpose" : "Documented reason"}
      <select value={value} onChange={(e) => set(e.target.value)}>
        <option value="">Choose a reason</option>
        <Options
          values={
            report
              ? ["access_review", "compliance_review", "security_incident"]
              : [
                  "security_incident",
                  "policy_violation",
                  "access_review",
                  "account_recovery",
                  "staff_reassignment",
                ]
          }
        />
      </select>
    </label>
  );
}
function Export({
  access,
  filters,
  days,
}: {
  access: Access;
  filters?: Filters;
  days?: number;
}) {
  const [reason, set] = useState(""),
    [open, ask] = useState(false);
  const cache = useQueryClient();
  const path = filters ? "events" : "analytics";
  const send = useMutation({
    mutationFn: () => {
      const { actor_id, ...others } = filters ?? {};
      return access.auth.post(
        "admin/" + path + "/export",
        exported,
        filters
          ? { reason, filters: { ...others, actor: actor_id } }
          : { reason, days },
      );
    },
    onSuccess: (data) => {
      const url = URL.createObjectURL(
        new Blob(["\uFEFF", data.csv], { type: "text/csv;charset=utf-8" }),
      );
      const a = document.createElement("a");
      a.href = url;
      a.download = "citizenpath-" + path + ".csv";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      void cache.invalidateQueries({ queryKey: ["events"] });
    },
  });
  return (
    <section className="card">
      <h2>Export report</h2>
      <p>
        {filters
          ? "Up to 500 matching events. Keep staff identifiers private."
          : "Aggregate metrics for the selected window."}{" "}
        Downloads are audited.
      </p>
      <div className="flex gap-3 flex-wrap items-end">
        <Reason report value={reason} set={set} />
        <button disabled={!reason || send.isPending} onClick={() => ask(true)}>
          <Download size={16} />
          Export CSV
        </button>
      </div>
      {send.error && <Notice>{message(send.error)}</Notice>}
      {send.data && (
        <p role="status">
          Exported {send.data.rows} rows.{" "}
          {send.data.more && "Limit reached. Narrow the date range."}
        </p>
      )}
      {open && (
        <Confirm
          title="Export report?"
          detail={
            "Purpose · " + readable(reason) + ". Store the file securely."
          }
          action="Download CSV"
          close={() => ask(false)}
          confirm={() => {
            ask(false);
            send.mutate();
          }}
        />
      )}
    </section>
  );
}
function People(access: Access) {
  const [filters, set] = useState<Filters>({}),
    [page, go] = useState(0),
    [id, open] = useState("");
  const list = useQuery({
    queryKey: ["users", access.staff.session_id, page, filters],
    enabled: !id,
    queryFn: ({ signal }) =>
      access.auth.get("admin/users", directory, signal, {
        offset: page * 20,
        ...filters,
      }),
  });
  function update(k: string, v: string) {
    const next = { ...filters };
    if (v) next[k] = v;
    else delete next[k];
    set(next);
    go(0);
  }
  if (id) return <Profile access={access} id={id} close={() => open("")} />;
  return (
    <>
      <h1>Users</h1>
      <p className="mb-5">
        Account lifecycle and access · Search by account UUID or prefix.
      </p>
      <section className="card">
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4 mb-4">
          <label>
            Account ID
            <input
              type="search"
              maxLength={36}
              value={filters.search ?? ""}
              onChange={(e) => update("search", e.target.value.trim())}
            />
          </label>
          {Object.entries({
            role: roles,
            status: statuses,
            verified: ["true", "false"],
          }).map(([k, values]) => (
            <label key={k}>
              {k === "verified" ? "Email verified" : readable(k)}
              <select
                value={filters[k] ?? ""}
                onChange={(e) => update(k, e.target.value)}
              >
                <option value="">All</option>
                <Options values={values} />
              </select>
            </label>
          ))}
        </div>
        {list.error ? (
          <Notice retry={() => void list.refetch()}>
            {message(list.error)}
          </Notice>
        ) : !list.data ? (
          <p role="status">Loading accounts…</p>
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Account ID</th>
                    <th>Role</th>
                    <th>Status</th>
                    <th>Verified</th>
                    <th>Registered</th>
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
                          {r.id}
                        </button>
                      </td>
                      <td>{readable(r.role)}</td>
                      <td>
                        <span className="badge">{readable(r.status)}</span>
                      </td>
                      <td>{r.verified ? "Yes" : "No"}</td>
                      <td>{stamp(r.registered_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!list.data.items.length && <p>No matching accounts.</p>}
            <Pager page={page} more={list.data.more} go={go} />
          </>
        )}
      </section>
    </>
  );
}
function Profile({
  id,
  access,
  close,
}: {
  id: string;
  access: Access;
  close: () => void;
}) {
  const [reason, set] = useState(""),
    [role, pick] = useState(""),
    [cmd, ask] = useState<{
      action: string;
      version: number;
      session?: string;
    }>();
  const cache = useQueryClient();
  const result = useQuery({
    queryKey: ["users", access.staff.session_id, id],
    queryFn: ({ signal }) =>
      access.auth.get("admin/users/" + id, detail, signal),
  });
  const d = result.data;
  const can =
    d &&
    d.role !== "administrator" &&
    id !== access.staff.user_id &&
    ["active", "suspended"].includes(d.status);
  const send = useMutation({
    mutationFn: (body: object) =>
      access.auth.post("admin/users/" + id, decision, body),
    onSuccess: async () => {
      set("");
      pick("");
      await cache.invalidateQueries({ queryKey: ["users"] });
    },
  });
  return (
    <>
      <button onClick={close}>
        <ArrowLeft size={16} />
        Back to users
      </button>
      <h1 className="mt-4">Account details</h1>
      <p className="mb-4">{id}</p>
      {result.error ? (
        <Notice retry={() => void result.refetch()}>
          {message(result.error)}
        </Notice>
      ) : !d ? (
        <p>Loading account…</p>
      ) : (
        <>
          <section className="card">
            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <h2>
                  {readable(d.role)} · {readable(d.status)}
                </h2>
                <p>Email verified · {d.verified ? "Yes" : "No"}</p>
                <p>Registered · {stamp(d.registered_at)}</p>
                <p>
                  Erasure ·{" "}
                  {d.status === "closing"
                    ? "Queued since " + stamp(d.closing_at)
                    : "No pending request"}
                </p>
              </div>
              {can ? (
                <div>
                  <Reason value={reason} set={set} />
                  <p className="my-3">
                    Status and role changes revoke all sessions and pending
                    recovery links.
                  </p>
                  <button
                    disabled={!reason || send.isPending}
                    onClick={() =>
                      ask({
                        action:
                          d.status === "active" ? "suspend" : "reactivate",
                        version: d.version,
                      })
                    }
                  >
                    {d.status === "active"
                      ? "Suspend account"
                      : "Reactivate account"}
                  </button>
                  {d.status === "active" && staffRoles.includes(d.role) && (
                    <>
                      <label>
                        New staff role
                        <select
                          value={role}
                          onChange={(e) => pick(e.target.value)}
                        >
                          <option value="">Choose role</option>
                          <Options
                            values={staffRoles.filter((r) => r !== d.role)}
                          />
                        </select>
                      </label>
                      <button
                        disabled={!role || !reason || send.isPending}
                        onClick={() =>
                          ask({ action: "role", version: d.version })
                        }
                      >
                        Change role
                      </button>
                    </>
                  )}
                </div>
              ) : (
                <p>This account is protected from administrative changes.</p>
              )}
            </div>
          </section>
          {send.error && (
            <Notice retry={() => void result.refetch()}>
              {message(send.error)}
            </Notice>
          )}
          {send.data && (
            <p className="feedback" role="status">
              Recorded · {readable(send.data.outcome)}
            </p>
          )}
          <section className="card">
            <h2>Active sessions</h2>
            {!d.sessions.length && <p>No active sessions.</p>}
            {d.sessions.map((r) => (
              <div className="row flex-wrap event" key={r.id}>
                <div>
                  {stamp(r.created)}
                  <p>Session ending {r.id.slice(-8)}</p>
                </div>
                {can && (
                  <button
                    disabled={!reason || send.isPending}
                    onClick={() =>
                      ask({
                        action: "revoke",
                        version: d.version,
                        session: r.id,
                      })
                    }
                  >
                    Revoke session
                  </button>
                )}
              </div>
            ))}
            {d.more && <p>Showing the 50 newest active sessions.</p>}
          </section>
          {cmd && (
            <Confirm
              title={readable(cmd.action) + " · confirm change?"}
              detail={
                id +
                " · " +
                readable(reason) +
                (cmd.action === "role"
                  ? " · " + role
                  : cmd.session
                    ? " · session ending " + cmd.session.slice(-8)
                    : "")
              }
              action="Confirm change"
              close={() => ask(undefined)}
              confirm={() => {
                send.mutate({
                  ...cmd,
                  reason,
                  role: cmd.action === "role" ? role : undefined,
                });
                ask(undefined);
              }}
            />
          )}
        </>
      )}
    </>
  );
}
function Cards({ values }: { values: Record<string, number | string | null> }) {
  return (
    <dl className="grid gap-3 grid-cols-2 xl:grid-cols-4 my-4">
      {Object.entries(values).map(([key, v]) => (
        <div className="tile" key={key}>
          <dt>{readable(key)}</dt>
          <dd>{display(v)}</dd>
        </div>
      ))}
    </dl>
  );
}
function Reports({ access, overview }: { access: Access; overview: boolean }) {
  const [days, set] = useState(30);
  const q = useQuery({
    queryKey: ["analytics", access.staff.session_id, days],
    queryFn: ({ signal }) =>
      access.auth.get("admin/analytics", analytics, signal, { days }),
  });
  const d = q.data;
  const peak = Math.max(1, ...(d?.trend.map((r) => r.registrations) ?? []));
  return (
    <>
      {!overview && (
        <div className="row flex-wrap mb-4">
          <h1>Analytics</h1>
          <label>
            Reporting window
            <select value={days} onChange={(e) => set(Number(e.target.value))}>
              {[7, 30, 90].map((n) => (
                <option key={n} value={n}>
                  {n} UTC days
                </option>
              ))}
            </select>
          </label>
        </div>
      )}
      {q.error ? (
        <Notice retry={() => void q.refetch()}>
          {message(q.error)} Operations unavailable.
        </Notice>
      ) : !d ? (
        <p role="status">Loading aggregates…</p>
      ) : (
        <>
          <section className="card mt-4">
            <div className="row">
              <h2>Operations</h2>
              <button
                aria-label="Refresh metrics"
                onClick={() => void q.refetch()}
              >
                <RefreshCw size={16} />
              </button>
            </div>
            <p>
              As of {stamp(d.as_of)} · {days} UTC days
            </p>
            <Cards
              values={{
                backend: d.backend,
                database: d.database,
                worker: d.worker,
                failed_imports: d.imports.failed,
                pending_reviews: d.backlog.in_review,
                awaiting_publication: d.backlog.approved,
                sources_due: d.backlog.sources_due,
                missing_licensing: d.backlog.missing_licensing,
              }}
            />
          </section>
          {!overview && (
            <>
              <section className="card">
                <h2>Registration trend</h2>
                <p>
                  New accounts by UTC date. Earlier records with unknown dates
                  are excluded.
                </p>
                <div className="bars" aria-hidden="true">
                  {d.trend.map((r) => (
                    <div
                      key={r.date}
                      title={r.date + " · " + r.registrations}
                      style={{ height: (100 * r.registrations) / peak + "%" }}
                    />
                  ))}
                </div>
                <div className="row">
                  <small>{d.trend[0]?.date}</small>
                  <small>{d.trend.at(-1)?.date}</small>
                </div>
                <details className="mt-4">
                  <summary>Daily registration totals</summary>
                  <dl>
                    {d.trend.map((r) => (
                      <div className="row" key={r.date}>
                        <dt>{r.date}</dt>
                        <dd>{r.registrations}</dd>
                      </div>
                    ))}
                  </dl>
                </details>
              </section>
              <section className="card">
                <h2>Accounts and learning</h2>
                <p>
                  Active learners recorded a lesson, practice or mock
                  observation. Daily and monthly use today and the last 30 UTC
                  dates. Day 7 counts a return exactly seven dates after
                  registration. Learner cohorts under five are suppressed.
                </p>
                <Cards values={d.metrics} />
              </section>
              <section className="card">
                <h2>Visible bilingual inventory</h2>
                <p>
                  English and French share one eligible record per revision.
                </p>
                <Cards values={d.inventory} />
                <h2>Editorial status</h2>
                <Cards values={d.backlog} />
                <h2>Import receipts</h2>
                <Cards values={d.imports} />
              </section>
              <Export key={days} access={access} days={days} />
            </>
          )}
        </>
      )}
    </>
  );
}
function Timeline(access: Access) {
  const [filters, set] = useState<Filters>(() => range(new Date())),
    [draft, edit] = useState<Filters>(filters),
    [page, go] = useState(0);
  const list = useQuery({
    queryKey: ["events", access.staff.session_id, filters, page],
    queryFn: ({ signal }) =>
      access.auth.get("admin/events", events, signal, {
        ...filters,
        offset: page * 25,
      }),
  });
  return (
    <>
      <h1>Audit timeline</h1>
      <p className="mb-4">
        Editorial, import, account and export events · Up to 90 UTC dates.
      </p>
      <form
        className="card"
        onSubmit={(e) => {
          e.preventDefault();
          set(draft);
          go(0);
        }}
      >
        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-3">
          {[
            "start",
            "end",
            "actor_id",
            "action",
            "resource",
            "outcome",
            "request_id",
          ].map((k) => {
            const date = k === "start" || k === "end";
            return (
              <label key={k}>
                {readable(k)}
                <input
                  required={date}
                  type={date ? "date" : "text"}
                  max={date ? range(new Date()).end : undefined}
                  value={draft[k] ?? ""}
                  onChange={(e) => {
                    const n = { ...draft };
                    if (e.target.value) n[k] = e.target.value;
                    else delete n[k];
                    edit(n);
                  }}
                />
              </label>
            );
          })}
        </div>
        <button type="submit" className="primary mt-4">
          Apply filters
        </button>
      </form>
      {list.error ? (
        <Notice retry={() => void list.refetch()}>{message(list.error)}</Notice>
      ) : !list.data ? (
        <p>Loading events…</p>
      ) : (
        <>
          <section className="card">
            <h2>Matching events</h2>
            <p>
              {filters.start} – {filters.end} UTC · Expand for identifiers and
              decision context.
            </p>
            {!list.data.items.length && <p>No matching events.</p>}
            {list.data.items.map((e) => (
              <details className="event" key={e.event}>
                <summary>
                  <span className="badge">{readable(e.action)}</span>{" "}
                  {stamp(e.at)} · {display(e.outcome)}
                </summary>
                <dl>
                  {Object.entries(e).map(([k, v]) => (
                    <div className="row flex-wrap" key={k}>
                      <dt>{readable(k)}</dt>
                      <dd>{display(v || null)}</dd>
                    </div>
                  ))}
                </dl>
              </details>
            ))}
            <Pager page={page} more={list.data.more} go={go} />
          </section>
          {JSON.stringify(draft) === JSON.stringify(filters) && (
            <Export
              key={JSON.stringify(filters)}
              access={access}
              filters={filters}
            />
          )}
        </>
      )}
    </>
  );
}
export default function StaffTools({
  section,
  ...access
}: Access & { section: string }) {
  return (
    <div className="learning author staff-tools">
      {section === "/users" ? (
        <People {...access} />
      ) : section === "/audit" ? (
        <Timeline {...access} />
      ) : (
        <Reports access={access} overview={section === "/"} />
      )}
    </div>
  );
}
