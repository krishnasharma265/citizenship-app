import { useState, type ReactNode } from "react";
import { useMutation } from "@tanstack/react-query";
import { Plus, Trash2, Save, Eye } from "lucide-react";
import { Notice, Confirm } from "../../ui/shared";
import { Evidence } from "../learning/Editor";
import { ChapterPin, Picker, useIndex } from "../learning/Parts";
import {
  type Access,
  type Pin,
  imported,
  label,
  name,
  message,
} from "../learning/model";
import {
  type Question,
  type Proposal,
  type Specs,
  formats,
  levels,
  languages,
  available,
  binary,
  option,
  validate,
} from "./model";

function Placement({ access, pin }: { access: Access; pin: Pin }) {
  const lookup = useIndex(access, "concept", pin, 0, 1);
  const topic = lookup.data?.items[0]?.topic;
  return (
    <div className="pin-info">
      <strong>{name(pin)}</strong>
      {topic ? (
        <>
          <p>Topic · {name(topic)}</p>
          <ChapterPin access={access} topic={topic} />
        </>
      ) : (
        <p>
          {lookup.isLoading ? "Resolving hierarchy…" : "Check concept revision"}
        </p>
      )}
    </div>
  );
}
export function QuestionPreview({
  q,
  access,
}: {
  q: Question;
  access: Access;
}) {
  return (
    <section className="card preview">
      <h2>Staff preview</h2>
      <p>
        {label(q.pool)} · {label(q.difficulty)} · {label(q.format)}
      </p>
      <div className="languages">
        {languages.map((l) => (
          <article key={l} lang={l}>
            <small>{l === "en" ? "English" : "Français"}</small>
            <h3>{q.prompt[l]}</h3>
            <ol className="list-decimal pl-5">
              {q.options.map((o) => (
                <li key={o.key}>
                  {o.label[l]}{" "}
                  {q.correct === o.key && (
                    <span className="badge">
                      {l === "en" ? "Correct" : "Bonne réponse"}
                    </span>
                  )}
                </li>
              ))}
            </ol>
            <p className="whitespace-pre-wrap">{q.explanation[l]}</p>
          </article>
        ))}
      </div>
      {q.concepts.map((p) => (
        <Placement key={p.key} access={access} pin={p} />
      ))}
      <References doc={q} />
    </section>
  );
}
function References({ doc }: { doc: Question | Proposal }) {
  return (
    <>
      <p>Sources · {doc.sources.map(name).join(", ") || "None selected"}</p>
      <p>
        Review due {doc.review_due} · Verified {doc.verified_on ?? "—"} · Rights{" "}
        {doc.reuse} {doc.rights_record}
      </p>
      <p>
        Effective from {doc.effective_from ?? "—"} until{" "}
        {doc.effective_until ?? "—"}
      </p>
    </>
  );
}
export function RulePreview({
  doc,
  counts,
}: {
  doc: Proposal | Specs["baseline"];
  counts: Specs["inventory"];
}) {
  const n = available(counts, doc.formats);
  return (
    <section className="card preview">
      <h2>
        {"kind" in doc ? "Proposal" : "Active baseline"} · r{doc.revision}
      </h2>
      <p>
        {doc.count} questions · {doc.duration_seconds} seconds · Pass at{" "}
        {doc.threshold} correct
      </p>
      <p>
        {doc.languages.join(" / ").toUpperCase()} ·{" "}
        {doc.formats.map(label).join(", ")} · Random without replacement
      </p>
      <p className="feedback" role="status">
        {n} eligible now ·{" "}
        {n >= doc.count
          ? "Sufficient inventory"
          : doc.count - n + " more required"}
      </p>
      {"kind" in doc ? (
        <References doc={doc} />
      ) : (
        <p>
          Evidence · {doc.sources.join(", ")} · Effective {doc.effective_from}{" "}
          until {doc.effective_until ?? "—"}
        </p>
      )}
    </section>
  );
}

type Props<T> = {
  access: Access;
  initial: T;
  close: () => void;
  saved: (id: string, key: string) => void;
};
function Form<T extends Question | Proposal>({
  access,
  initial,
  close,
  saved,
  children,
  preview,
}: Props<T> & {
  children: (d: T, change: (patch: Partial<T>) => void) => ReactNode;
  preview: (d: T) => ReactNode;
}) {
  const [d, set] = useState(initial),
    [issue, warn] = useState(""),
    [show, toggle] = useState(false),
    [discard, ask] = useState(false),
    [valid, checked] = useState(false);
  const save = useMutation({
    mutationFn: (dry: boolean) =>
      access.auth.post(
        "admin/content/import",
        imported,
        { schema_version: 1, items: [d] },
        { dry_run: String(dry) },
      ),
    onSuccess: (result, dry) => {
      const row = result.items[0];
      if (row.result === "unchanged")
        warn("This revision already exists. Check history.");
      else if (dry) checked(true);
      else saved(row.id, row.key);
    },
    onError: (e) => warn(message(e)),
  });
  const change = (patch: Partial<T>) => {
    set({ ...d, ...patch });
    checked(false);
    warn("");
  };
  function submit(dry: boolean) {
    const error = validate(d);
    warn(error ?? "");
    if (!error) save.mutate(dry);
  }
  return (
    <form
      className="author"
      onSubmit={(e) => {
        e.preventDefault();
        submit(false);
      }}
    >
      <div className="row mb-4 flex-wrap">
        <h1>
          {d.kind === "question"
            ? label(d.pool) + " question"
            : "Exam proposal"}{" "}
          · r{d.revision}
        </h1>
        <button type="button" onClick={() => toggle(!show)}>
          <Eye size={16} />
          {show ? "Hide preview" : "Preview"}
        </button>
      </div>
      {show && preview(d)}
      <fieldset disabled={save.isPending}>
        {children(d, change)}
        <section className="card">
          <h2>Official references</h2>
          <Picker
            kind="source"
            title="Source revisions"
            value={d.sources}
            change={(sources) => {
              set({ ...d, sources });
              checked(false);
              warn("");
            }}
            max={32}
            access={access}
          />
        </section>
        <Evidence
          d={d}
          specification={d.kind === "specification"}
          change={(fields) => {
            set({ ...d, ...fields });
            checked(false);
            warn("");
          }}
        />
        {issue && <Notice>{issue}</Notice>}
        {valid && <p role="status">Draft validated. No changes committed.</p>}
        <div className="row flex-wrap">
          <button
            type="button"
            onClick={() => (d === initial ? close() : ask(true))}
          >
            Cancel
          </button>
          <div className="flex gap-2 flex-wrap">
            <button type="button" onClick={() => submit(true)}>
              Validate draft
            </button>
            <button className="primary">
              <Save size={16} />
              Save draft
            </button>
          </div>
        </div>
      </fieldset>
      {discard && (
        <Confirm
          close={() => ask(false)}
          confirm={close}
          title="Discard unsaved changes?"
          detail="Saved revisions will be retained."
          action="Discard"
        />
      )}
    </form>
  );
}
export function QuestionForm(props: Props<Question>) {
  return (
    <Form
      {...props}
      preview={(q) => <QuestionPreview q={q} access={props.access} />}
    >
      {(q, change) => (
        <>
          <section className="card">
            <h2>Question details</h2>
            <p>
              The key and inventory are permanent. Each edit saves a new draft.
            </p>
            <div className="languages">
              <label>
                Question key
                <input
                  required
                  maxLength={80}
                  readOnly={q.revision > 1}
                  value={q.key}
                  onChange={(e) => change({ key: e.target.value })}
                />
              </label>
              <label>
                Difficulty
                <select
                  value={q.difficulty}
                  onChange={(e) =>
                    change({
                      difficulty: e.target.value as Question["difficulty"],
                    })
                  }
                >
                  {levels.map((l) => (
                    <option value={l} key={l}>
                      {label(l)}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            {(["prompt", "explanation"] as const).map((field) => (
              <div key={field} className="languages">
                {languages.map((l) => (
                  <label key={l}>
                    {l === "en" ? "English" : "French"} {field}
                    <textarea
                      rows={3}
                      lang={l}
                      required
                      maxLength={16000}
                      value={q[field][l]}
                      onChange={(e) =>
                        change({
                          [field]: { ...q[field], [l]: e.target.value },
                        })
                      }
                    />
                  </label>
                ))}
              </div>
            ))}
          </section>
          <section className="card">
            <h2>Answer choices</h2>
            <p>Choose one correct answer. Switching type resets all options.</p>
            <div className="types">
              {formats.map((f) => (
                <button
                  key={f}
                  type="button"
                  aria-pressed={f === q.format}
                  onClick={() => {
                    if (f !== q.format)
                      change({
                        format: f,
                        correct: "",
                        options:
                          f === "true_false" ? binary() : [option(), option()],
                      });
                  }}
                >
                  {label(f)}
                </button>
              ))}
            </div>
            {q.options.map((o, i) => (
              <div className="answer" key={o.key}>
                <label>
                  <input
                    aria-label={"Correct answer " + (i + 1)}
                    type="radio"
                    name="correct"
                    checked={q.correct === o.key}
                    onChange={() => change({ correct: o.key })}
                  />{" "}
                  {i + 1}
                </label>
                {languages.map((l) => (
                  <label key={l}>
                    {l === "en" ? "English" : "French"} option {i + 1}
                    <input
                      lang={l}
                      required
                      readOnly={q.format === "true_false"}
                      maxLength={16000}
                      value={o.label[l]}
                      onChange={(e) =>
                        change({
                          options: q.options.map((v) =>
                            v === o
                              ? {
                                  ...v,
                                  label: { ...v.label, [l]: e.target.value },
                                }
                              : v,
                          ),
                        })
                      }
                    />
                  </label>
                ))}
                {q.format === "multiple_choice" && (
                  <button
                    type="button"
                    aria-label={"Remove option " + (i + 1)}
                    disabled={q.options.length <= 2}
                    onClick={() =>
                      change({
                        options: q.options.filter((v) => v !== o),
                        correct: q.correct === o.key ? "" : q.correct,
                      })
                    }
                  >
                    <Trash2 size={16} />
                  </button>
                )}
              </div>
            ))}
            {q.format === "multiple_choice" && (
              <button
                type="button"
                disabled={q.options.length >= 8}
                onClick={() => change({ options: [...q.options, option()] })}
              >
                <Plus size={16} />
                Add option
              </button>
            )}
          </section>
          <section className="card">
            <h2>Curriculum</h2>
            <p>Each exact concept revision determines its topic and chapter.</p>
            <Picker
              title="Concepts"
              kind="concept"
              max={64}
              value={q.concepts}
              access={props.access}
              change={(concepts) => change({ concepts })}
            />
            {q.concepts.map((pin) => (
              <Placement key={pin.key} pin={pin} access={props.access} />
            ))}
          </section>
        </>
      )}
    </Form>
  );
}
export function ProposalForm(
  props: Props<Proposal> & { counts: Specs["inventory"] },
) {
  return (
    <Form
      {...props}
      preview={(d) => <RulePreview doc={d} counts={props.counts} />}
    >
      {(d, change) => (
        <section className="card">
          <h2>Mock examination rules</h2>
          <p>
            For independent review only. A proposal cannot activate new rules.
          </p>
          <div className="languages">
            {(["count", "duration_seconds", "threshold"] as const).map((k) => (
              <label key={k}>
                {k === "count"
                  ? "Question count"
                  : k === "threshold"
                    ? "Passing threshold"
                    : "Duration in seconds"}
                <input
                  type="number"
                  required
                  min={1}
                  max={k === "threshold" ? d.count : 2147483647}
                  value={d[k] || ""}
                  onChange={(e) => change({ [k]: Number(e.target.value) })}
                />
              </label>
            ))}
            <label>
              Selection policy
              <select value={d.policy} disabled>
                <option value="distinct_random_mock">
                  Random without replacement · Mock only
                </option>
              </select>
            </label>
          </div>
          <fieldset className="choices">
            <legend>Languages</legend>
            {languages.map((l) => (
              <label key={l}>
                <input
                  type="checkbox"
                  checked={d.languages.includes(l)}
                  onChange={(e) =>
                    change({
                      languages: e.target.checked
                        ? [...d.languages, l]
                        : d.languages.filter((v) => v !== l),
                    })
                  }
                />
                {l === "en" ? "English" : "French"}
              </label>
            ))}
          </fieldset>
          <fieldset className="choices">
            <legend>Question types</legend>
            {formats.map((f) => (
              <label key={f}>
                <input
                  type="checkbox"
                  checked={d.formats.includes(f)}
                  onChange={(e) =>
                    change({
                      formats: e.target.checked
                        ? [...d.formats, f]
                        : d.formats.filter((v) => v !== f),
                    })
                  }
                />
                {label(f)}
              </label>
            ))}
          </fieldset>
          <p role="status">
            {available(props.counts, d.formats)} eligible now ·{" "}
            {Math.max(0, d.count - available(props.counts, d.formats))} missing.
            Insufficient drafts can be saved but cannot be submitted.
          </p>
        </section>
      )}
    </Form>
  );
}
