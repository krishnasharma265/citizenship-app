import { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, ArrowLeft, Send, Archive, FilePlus2 } from "lucide-react";
import { Confirm, Notice } from "../../ui/shared";
import { type Access, label, message, states, action } from "../learning/model";
import { Pager, Status } from "../learning/Parts";
import {
  inventory,
  questionDetail,
  specifications,
  levels,
  formats,
  fresh,
  next,
  propose,
  available,
  type Pool,
  type Proposal,
  type Question,
} from "./model";
import {
  ProposalForm,
  QuestionForm,
  QuestionPreview,
  RulePreview,
} from "./Forms";
import "./bank.css";

export default function Bank({
  section,
  ...access
}: Access & { section: "questions" | "specifications" }) {
  const cache = useQueryClient();
  const [notice, set] = useState("");
  function changed(msg: string) {
    set(msg);
    void cache.invalidateQueries({ queryKey: ["bank"] });
    window.scrollTo(0, 0);
  }
  return (
    <div className="learning bank">
      {notice && (
        <div className="feedback row mb-4" role="status">
          {notice}
          <button onClick={() => set("")}>Dismiss</button>
        </div>
      )}
      {section === "questions" ? (
        <Questions access={access} changed={changed} />
      ) : (
        <Exams access={access} changed={changed} />
      )}
    </div>
  );
}
type Props = { access: Access; changed: (message: string) => void };
type Meta = { id: string; version: number; state: string; author: string };
function Decision({
  access,
  changed,
  row,
  latest,
  sufficient = true,
}: { row: Meta; latest: boolean; sufficient?: boolean } & Props) {
  const [open, ask] = useState(false);
  const [reason, explain] = useState("");
  const withdraw =
    access.staff.permissions.includes("content:approve") &&
    ["published", "expired"].includes(row.state);
  const submit =
    access.staff.permissions.includes("content:write") &&
    latest &&
    row.state === "draft" &&
    row.author === access.staff.user_id;
  const title = withdraw ? "Withdraw question" : "Submit for review";
  const send = useMutation({
    mutationFn: () =>
      access.auth.post("admin/content/" + row.id + "/actions", action, {
        version: row.version,
        action: withdraw ? "withdraw" : "submit",
        comment: withdraw ? reason.trim() : undefined,
        reason: withdraw ? "bank_withdrawal" : "ready_for_review",
      }),
    onSuccess: () =>
      changed(
        withdraw ? "Question withdrawn." : "Submitted for independent review.",
      ),
  });
  if (!withdraw && !submit) return null;
  return (
    <>
      {withdraw && (
        <label>
          Withdrawal reason
          <input
            maxLength={1000}
            value={reason}
            onChange={(e) => explain(e.target.value)}
          />
        </label>
      )}
      {send.error && <Notice>{message(send.error)}</Notice>}
      <button
        className="primary"
        disabled={(withdraw && !reason.trim()) || send.isPending || !sufficient}
        onClick={() => ask(true)}
      >
        {withdraw ? <Archive size={16} /> : <Send size={16} />}
        {title}
      </button>
      {open && (
        <Confirm
          title={title + "?"}
          action={title}
          detail={
            withdraw
              ? "This removes the revision from selection and can invalidate active attempts. Historical results remain pinned."
              : "Send this revision to an independent reviewer. No live rules or published content will change."
          }
          close={() => ask(false)}
          confirm={() => {
            ask(false);
            send.mutate();
          }}
        />
      )}
    </>
  );
}
type Selection = { id: string; key: string; latest: number };
function History({
  access,
  changed,
  pool,
  selected,
  select,
  edit,
}: {
  pool: Pool;
  selected: Selection;
  select: (r?: Selection) => void;
  edit: (d: Question) => void;
} & Props) {
  const [page, go] = useState(0);
  const { auth, staff } = access;
  const query = useQuery({
    queryKey: ["bank", staff.session_id, "history", selected.key, page],
    queryFn: ({ signal }) =>
      auth.get("admin/questions", inventory, signal, {
        key: selected.key,
        pool,
        offset: page * 8,
        limit: 8,
      }),
  });
  const entry = useQuery({
    queryKey: ["bank", staff.session_id, selected.id],
    queryFn: ({ signal }) =>
      auth.get("admin/content/" + selected.id, questionDetail, signal),
  });
  const back = (
    <button className="mb-4" onClick={() => select()}>
      <ArrowLeft size={16} />
      Back to questions
    </button>
  );
  if (query.error || entry.error)
    return (
      <>
        {back}
        <Notice
          retry={() => {
            void query.refetch();
            void entry.refetch();
          }}
        >
          Could not load revision.
        </Notice>
      </>
    );
  if (!query.data || !entry.data)
    return (
      <>
        {back}
        <p role="status">Loading question…</p>
      </>
    );
  const d = entry.data.document;
  const latest = d.revision === query.data.items[0]?.latest;
  return (
    <>
      {back}
      <div className="row flex-wrap mb-4">
        <div>
          <h2>
            {d.key} · r{d.revision}
          </h2>
          <p>{label(entry.data.state)}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {staff.permissions.includes("content:write") && latest && (
            <button onClick={() => edit(next(d))}>
              <FilePlus2 size={16} />
              {entry.data.state === "draft" ? "Edit draft" : "New revision"}
            </button>
          )}
          <Decision
            access={access}
            changed={changed}
            latest={latest}
            row={{ ...entry.data, id: selected.id }}
          />
        </div>
      </div>
      <QuestionPreview access={access} q={d} />
      <section className="card mt-4">
        <h2>Revision history</h2>
        {query.data.items.map((r) => (
          <button
            key={r.id}
            className="history"
            aria-current={selected.id === r.id}
            onClick={() => select(r)}
          >
            r{r.revision} · {r.prompt.en}
            <Status row={r} />
          </button>
        ))}
        <Pager page={page} go={go} more={query.data.more} />
      </section>
    </>
  );
}
function Questions({ access, changed }: Props) {
  const [pool, switchPool] = useState<Pool>("practice"),
    [page, go] = useState(0);
  const [filters, filter] = useState<Record<string, string>>({});
  const [search, type] = useState(""),
    [term, apply] = useState("");
  const [selected, select] = useState<Selection>(),
    [draft, edit] = useState<Question>();
  useEffect(() => {
    const t = setTimeout(() => apply(search), 250);
    return () => clearTimeout(t);
  }, [search]);
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [selected, draft]);
  const params = {
    ...filters,
    pool,
    search: term,
    offset: page * 10,
    limit: 10,
  };
  const { data, error, refetch } = useQuery({
    queryKey: ["bank", access.staff.session_id, params],
    queryFn: ({ signal }) =>
      access.auth.get("admin/questions", inventory, signal, params),
  });
  if (draft)
    return (
      <QuestionForm
        initial={draft}
        access={access}
        close={() => edit(undefined)}
        saved={(id, key) => {
          edit(undefined);
          select({ id, key, latest: draft.revision });
          changed("Question draft saved.");
        }}
      />
    );
  if (selected)
    return <History {...{ access, changed, pool, selected, select, edit }} />;
  function update(key: string, value: string) {
    const f = { ...filters };
    if (value) f[key] = value;
    else delete f[key];
    filter(f);
    go(0);
  }
  return (
    <>
      <div className="row flex-wrap mb-5">
        <div>
          <h1>Question bank</h1>
          <p>English and French · Separate practice and mock inventories</p>
        </div>
        {access.staff.permissions.includes("content:write") && (
          <button className="primary" onClick={() => edit(fresh(pool))}>
            <Plus size={16} />
            New {pool} question
          </button>
        )}
      </div>
      <section className="card">
        <div className="types">
          {(["practice", "mock"] as const).map((p) => (
            <button
              key={p}
              aria-pressed={p === pool}
              onClick={() => {
                switchPool(p);
                go(0);
                filter({});
                type("");
                apply("");
              }}
            >
              {p === "mock" ? "Mock examination" : "Practice"}
            </button>
          ))}
        </div>
        <div className="filters">
          <input
            type="search"
            maxLength={120}
            aria-label="Search questions"
            placeholder="Prompt or key"
            value={search}
            onChange={(e) => {
              type(e.target.value);
              go(0);
            }}
          />
          {Object.entries({
            difficulty: levels,
            format: formats,
            state: states,
          }).map(([key, choices]) => (
            <select
              aria-label={label(key)}
              key={key}
              value={filters[key] ?? ""}
              onChange={(e) => update(key, e.target.value)}
            >
              <option value="">
                {key === "difficulty"
                  ? "All levels"
                  : key === "state"
                    ? "All statuses"
                    : "All types"}
              </option>
              {choices.map((s) => (
                <option key={s} value={s}>
                  {label(s)}
                </option>
              ))}
            </select>
          ))}
          {["chapter", "topic"].map((k) => (
            <input
              key={k}
              aria-label={label(k) + " key"}
              placeholder={label(k) + " key"}
              maxLength={80}
              value={filters[k] ?? ""}
              onChange={(e) => update(k, e.target.value)}
            />
          ))}
        </div>
        {error ? (
          <Notice retry={() => refetch()}>
            Cannot load inventory. Check the chapter and topic keys.
          </Notice>
        ) : !data ? (
          <p role="status">Loading inventory…</p>
        ) : (
          <>
            <div className="figures">
              {[
                ["Revisions", data.total],
                ["Eligible now", data.eligible],
                [
                  "English / French",
                  data.languages.en + " / " + data.languages.fr,
                ],
                ["Chapters", data.chapters],
                ["Topics", data.topics],
              ].map(([k, v]) => (
                <div key={k}>
                  <small>{k}</small>
                  <strong>{v}</strong>
                </div>
              ))}
            </div>
            <p>
              Coverage counts eligible questions in these results. Status and
              difficulty include all matching revisions.
            </p>
            <div className="facets">
              {[data.difficulty, data.states].map((group, i) => (
                <div key={i}>
                  {Object.entries(group).map(([k, v]) => (
                    <span className="badge" key={k}>
                      {label(k)} · {v}
                    </span>
                  ))}
                </div>
              ))}
            </div>
            {data.items.length ? (
              <div
                className="table-wrap"
                role="region"
                aria-label="Question results"
                tabIndex={0}
              >
                <table aria-label="Questions">
                  <thead>
                    <tr>
                      <th>Revision</th>
                      <th>Prompt</th>
                      <th>Type and level</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.items.map((r) => (
                      <tr key={r.id}>
                        <td>r{r.revision}</td>
                        <td>
                          <button
                            className="title-link"
                            onClick={() => select(r)}
                          >
                            {r.prompt.en}
                          </button>
                          <div lang="fr">{r.prompt.fr}</div>
                          <small>{r.key}</small>
                        </td>
                        <td>
                          {label(r.format)}
                          <p>{label(r.difficulty)}</p>
                        </td>
                        <td>
                          <Status row={r} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p role="status" className="py-8 text-center">
                No matching questions.
              </p>
            )}
            <Pager page={page} go={go} more={data.more} />
          </>
        )}
      </section>
    </>
  );
}
function Exams({ access, changed }: Props) {
  const [page, go] = useState(0),
    [draft, edit] = useState<Proposal>(),
    [id, select] = useState("");
  const { auth, staff } = access;
  const canWrite = staff.permissions.includes("content:write");
  const { data, error, refetch } = useQuery({
    queryKey: ["bank", staff.session_id, "specifications", page],
    queryFn: ({ signal }) =>
      auth.get("admin/specifications", specifications, signal, {
        offset: page * 8,
        limit: 8,
      }),
  });
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [draft]);
  if (!data && error)
    return (
      <Notice retry={() => refetch()}>Unable to load specifications.</Notice>
    );
  if (!data) return <p role="status">Loading rules…</p>;
  if (draft)
    return (
      <ProposalForm
        counts={data.inventory}
        initial={draft}
        access={access}
        close={() => edit(undefined)}
        saved={(rid) => {
          edit(undefined);
          go(0);
          select(rid);
          changed("Proposal saved. Active rules are unchanged.");
        }}
      />
    );
  const row = data.items.find((r) => r.id === id) ?? data.items[0];
  const latest = row?.document.revision === data.latest;
  const enough =
    row &&
    available(data.inventory, row.document.formats) >= row.document.count;
  return (
    <>
      <div className="row mb-5 flex-wrap">
        <div>
          <h1>Mock examinations</h1>
          <p>
            Rules for Canadian practice exams · Proposals cannot activate live
            changes.
          </p>
        </div>
        {canWrite && (
          <button className="primary" onClick={() => edit(propose(data))}>
            <Plus size={16} />
            New from baseline
          </button>
        )}
      </div>
      {error && (
        <Notice retry={() => refetch()}>
          Inventory may be stale. Refresh before submitting.
        </Notice>
      )}
      <RulePreview doc={data.baseline} counts={data.inventory} />
      <p className="mb-4">
        Eligible mock questions ·{" "}
        {formats
          .map((f) => label(f) + " " + (data.inventory[f] ?? 0))
          .join(" · ")}
      </p>
      <section className="card">
        <h2>Proposal history</h2>
        {data.items.length === 0 && <p>No proposals yet.</p>}
        {data.items.map((r) => (
          <button
            className="history"
            key={r.id}
            aria-current={row.id === r.id}
            onClick={() => select(r.id)}
          >
            r{r.document.revision} · {r.document.count} questions ·{" "}
            {r.document.effective_from}
            <span className="badge">{label(r.state)}</span>
          </button>
        ))}
        <Pager
          page={page}
          more={data.more}
          go={(p) => {
            go(p);
            select("");
          }}
        />
      </section>
      {row && (
        <div className="mt-4">
          <RulePreview doc={row.document} counts={data.inventory} />
          <div className="flex gap-2 flex-wrap mt-3">
            {canWrite && latest && (
              <button onClick={() => edit(next(row.document))}>
                New revision
              </button>
            )}
            <Decision
              {...{ access, changed, row, latest }}
              sufficient={!!enough && !error}
            />
          </div>
        </div>
      )}
    </>
  );
}
