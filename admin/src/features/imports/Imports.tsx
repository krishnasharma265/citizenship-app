import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Upload, Download, RefreshCw } from "lucide-react";
import { Confirm, Notice } from "../../ui/shared";
import { type Access, label } from "../learning/model";
import { Pager } from "../learning/Parts";
import {
  type Receipt,
  choices,
  policies,
  history,
  receipt,
  metrics,
  download,
  failure,
} from "./model";
import "./imports.css";
function Summary({ data }: { data: Receipt }) {
  return (
    <>
      <div className="grid grid-cols-2 md:grid-cols-3 gap-2 my-4">
        {Object.entries(metrics).map(([k, v]) => (
          <div key={k} className="metric">
            <strong>{data[k as keyof typeof metrics]}</strong> {v}
          </div>
        ))}
      </div>
      <details>
        <summary>Receipt and revision IDs</summary>
        <p>Import {data.id}</p>
        <p>SHA-256 {data.checksum}</p>
        <p>Request {data.request_id}</p>
        {data.items?.map((item) => (
          <p key={item.id}>
            {item.key} · r{item.revision} · {item.id}
          </p>
        ))}
      </details>
    </>
  );
}
function Records({ data }: { data: Receipt }) {
  const [page, go] = useState(0),
    [issues, set] = useState(false);
  const rows = (data.records ?? []).filter(
    (r) => !issues || r.errors.length || r.warnings.length,
  );
  return (
    <>
      <div className="row flex-wrap my-4">
        <button
          aria-pressed={issues}
          onClick={() => {
            set(!issues);
            go(0);
          }}
        >
          Errors and warnings only
        </button>
        <button onClick={() => download(data)}>
          <Download size={16} />
          Download report
        </button>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Record</th>
              <th>Stable key</th>
              <th>Action</th>
              <th>Validation details</th>
            </tr>
          </thead>
          <tbody>
            {rows.slice(page * 20, page * 20 + 20).map((r) => (
              <tr key={r.record}>
                <td>{r.record}</td>
                <td>
                  {r.key || "—"} {r.revision && "· r" + r.revision}
                </td>
                <td>
                  <span
                    className={
                      "badge " +
                      (r.errors.length ? "state-rejected" : "state-draft")
                    }
                  >
                    {label(r.operation)}
                  </span>
                </td>
                <td>
                  {r.errors.map((e, i) => (
                    <p key={i}>Error · {e}</p>
                  ))}
                  {r.warnings.map((w, i) => (
                    <p key={i}>Warning · {w}</p>
                  ))}
                  {!r.errors.length && !r.warnings.length && "Structure valid"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!rows.length && <p>No matching records.</p>}
      <Pager page={page} more={rows.length > (page + 1) * 20} go={go} />
    </>
  );
}
function History({ auth, staff }: Access) {
  const [page, go] = useState(0);
  const list = useQuery({
    queryKey: ["imports", staff.session_id, page],
    queryFn: ({ signal }) =>
      auth.get("admin/imports", history, signal, { offset: page * 20 }),
  });
  return (
    <section className="card">
      <div className="row">
        <h2>My import history</h2>
        <button onClick={() => void list.refetch()}>
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>
      <p>
        Validation and execution have separate receipts. Only completed
        executions save drafts.
      </p>
      {list.error ? (
        <Notice retry={() => void list.refetch()}>{failure(list.error)}</Notice>
      ) : !list.data ? (
        <p>Loading history…</p>
      ) : (
        <>
          {!list.data.items.length && (
            <p className="my-4">No previous imports.</p>
          )}
          {list.data.items.map((d) => (
            <details key={d.request_id} className="event">
              <summary>
                <span className="badge">{label(d.outcome)}</span>{" "}
                {new Date(d.at).toLocaleString()} ·{" "}
                {d.file_format.toUpperCase()} v{d.schema_version} ·{" "}
                {d.content_type} · {d.policy} · {d.total} records
              </summary>
              {d.code && <p>{label(d.code)}</p>}
              <Summary data={d} />
            </details>
          ))}
          <Pager page={page} go={go} more={list.data.more} />
        </>
      )}
    </section>
  );
}
export default function Imports(access: Access) {
  const cache = useQueryClient();
  const [file, pick] = useState<File>(),
    [type, choose] = useState("mixed"),
    [policy, set] = useState("create"),
    [confirm, ask] = useState(false),
    [preview, show] = useState<Receipt>(),
    [outcome, finish] = useState<Receipt>();
  const format = file?.name.split(".").pop()?.toLowerCase();
  const invalid =
    file &&
    (!/\.(csv|json)$/i.test(file.name)
      ? "Choose a .json or .csv file."
      : file.size > 2097152 || !file.size
        ? "Choose a nonempty file up to 2 MiB."
        : "");
  const send = useMutation({
    mutationFn: async (execute: boolean) => {
      if (!file || !format || invalid) throw new Error();
      const params: Record<string, string> = {
        content_type: type,
        file_format: format,
        policy,
      };
      if (execute && preview) params.confirmation = preview.id;
      const blob = file.slice(
        0,
        file.size,
        format === "csv" ? "text/csv" : "application/json",
      );
      return access.auth.post(
        "admin/imports/" + (execute ? "execute" : "preview"),
        receipt,
        blob,
        params,
      );
    },
    onSuccess: (result, execute) => {
      if (execute) finish(result);
      else show(result);
      void cache.invalidateQueries({
        predicate: (q) =>
          ["imports", "reviews", "bank", "learning", "legal"].includes(
            String(q.queryKey[0]),
          ),
      });
    },
  });
  function reset() {
    send.reset();
    show(undefined);
    finish(undefined);
    ask(false);
  }
  return (
    <div className="learning author imports">
      <h1>Bulk imports</h1>
      <p className="mb-5">
        Create bilingual drafts · No automatic approval or publication
      </p>
      <section className="card">
        <h2>1 · Prepare a file</h2>
        <p>UTF-8 · Schema v1 · Up to 500 records and 2 MiB per atomic batch.</p>
        <div className="flex flex-wrap gap-4 my-3">
          {["example.json", "example.csv", "schema.json"].map((v, i) => (
            <a key={v} download href={"/import-v1/" + v}>
              <Download size={15} />
              {["JSON template", "CSV template", "JSON schema"][i]}
            </a>
          ))}
        </div>
        <p>
          Templates contain synthetic test records. Replace every example, key
          and reference before use outside testing.
        </p>
        <fieldset disabled={send.isPending}>
          <div className="languages">
            <label>
              Content type
              <select
                value={type}
                onChange={(e) => {
                  reset();
                  choose(e.target.value);
                }}
              >
                {Object.entries(choices).map(([v, t]) => (
                  <option key={v} value={v}>
                    {t}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Duplicate policy
              <select
                value={policy}
                onChange={(e) => {
                  reset();
                  set(e.target.value);
                }}
              >
                {Object.entries(policies).map(([v, t]) => (
                  <option key={v} value={v}>
                    {t}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <label>
            Import file
            <input
              type="file"
              accept=".json,.csv"
              onChange={(e) => {
                reset();
                pick(e.target.files?.[0]);
              }}
            />
          </label>
          {invalid && <Notice>{invalid}</Notice>}
          <button
            className="primary mt-4"
            disabled={!file || !!invalid}
            onClick={() => {
              reset();
              send.mutate(false);
            }}
          >
            <Upload size={16} />
            Validate file
          </button>
        </fieldset>
      </section>
      {send.isPending && (
        <p role="status" className="feedback">
          {send.variables ? "Importing drafts…" : "Validating records…"}
        </p>
      )}
      {send.error && (
        <Notice>
          {failure(send.error)} Check history before retrying the same
          confirmation.
        </Notice>
      )}
      {preview && (
        <section className="card">
          <h2>2 · Validation preview</h2>
          <p>
            Structural validation cannot establish accuracy, translation quality
            or licensing permissions. Independent review remains mandatory.
          </p>
          <Summary data={preview} />
          {preview.invalid > 0 ? (
            <Notice>
              Correct all errors and validate again. No drafts were saved.
            </Notice>
          ) : (
            !outcome && (
              <button
                className="primary mt-4"
                disabled={send.isPending}
                onClick={() => ask(true)}
              >
                Confirm import
              </button>
            )
          )}
          {outcome &&
            (outcome.outcome === "completed" ? (
              <p role="status" className="feedback mt-3">
                Import complete · {outcome.items?.length} drafts saved ·{" "}
                {outcome.skipped} skipped
              </p>
            ) : (
              <Notice>
                {outcome.outcome === "stale"
                  ? "Preview expired or editorial data changed. Validate again."
                  : "Import failed. " + (outcome.code ?? "Check history.")}{" "}
                No drafts saved.
              </Notice>
            ))}
          <Records key={preview.id} data={preview} />
        </section>
      )}
      {confirm && preview && (
        <Confirm
          title="Import this batch?"
          action="Import drafts"
          detail={
            file?.name +
            " · " +
            type +
            " · " +
            policy +
            " · " +
            preview.creations +
            " new · " +
            preview.revisions +
            " revisions · " +
            preview.skipped +
            " skipped · SHA-256 " +
            preview.checksum.slice(0, 16) +
            "…"
          }
          close={() => ask(false)}
          confirm={() => {
            ask(false);
            send.mutate(true);
          }}
        />
      )}
      <History {...access} />
    </div>
  );
}
