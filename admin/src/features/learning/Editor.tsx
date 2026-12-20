import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Eye, Save, Check } from "lucide-react";
import { Confirm, Notice } from "../../ui/shared";
import {
  type Access,
  type Draft,
  imported,
  label,
  message,
  validate,
} from "./model";
import { Picker, Preview, ChapterPin } from "./Parts";
export function Editor({
  access,
  initial,
  close,
  saved,
}: {
  access: Access;
  initial: Draft;
  close: () => void;
  saved: (id: string, key: string) => void;
}) {
  const [d, set] = useState(initial),
    [preview, show] = useState(false),
    [confirm, ask] = useState(false),
    [issue, warn] = useState(""),
    [valid, checked] = useState(false);
  const mutation = useMutation({
    mutationFn: async (dry: boolean) => {
      const result = await access.auth.post(
        "admin/content/import",
        imported,
        { schema_version: 1, items: [d] },
        { dry_run: String(dry) },
      );
      if (result.items[0].result === "unchanged")
        throw Error("This revision already exists.");
      return result.items[0];
    },
    onSuccess: (row, dry) => {
      if (dry) checked(true);
      else saved(row.id, row.key);
    },
    onError: (e) =>
      warn(
        e.message === "This revision already exists." ? e.message : message(e),
      ),
  });
  function change(p: Partial<Draft>) {
    set({ ...d, ...p });
    warn("");
    checked(false);
  }
  const update = (dry: boolean) => {
    const err = validate(d);
    warn(err ?? "");
    if (!err) mutation.mutate(dry);
  };
  const props = { access, exclude: d.key };
  return (
    <form
      className="author"
      onSubmit={(e) => {
        e.preventDefault();
        update(false);
      }}
    >
      <div className="row flex-wrap mb-5">
        <div>
          <h2>
            {label(d.kind)} draft · r{d.revision}
          </h2>
          <p>
            Each save creates an immutable revision. Publication requires
            separate review.
          </p>
        </div>
        <button type="button" onClick={() => show(!preview)}>
          <Eye size={17} />
          {preview ? "Hide preview" : "Preview"}
        </button>
      </div>
      {preview && <Preview d={d} />}
      <fieldset disabled={mutation.isPending}>
        <section className="card">
          <h2>Content</h2>
          <div className="languages">
            <label>
              Stable key
              <input
                required
                pattern="[a-z][a-z0-9_\-]*"
                maxLength={80}
                readOnly={d.revision > 1}
                value={d.key}
                onChange={(e) => change({ key: e.target.value })}
              />
              <small>
                Lowercase letters, numbers, hyphens and underscores. Start with
                a letter.
              </small>
            </label>
            <label>
              Position
              <input
                type="number"
                min={1}
                max={1000000}
                required
                value={d.position || ""}
                onChange={(e) => change({ position: Number(e.target.value) })}
              />
            </label>
          </div>
          <div className="languages">
            {(["en", "fr"] as const).map((l) => {
              const field =
                d.kind === "lesson"
                  ? "body"
                  : d.kind === "concept"
                    ? "description"
                    : null;
              const lang = l === "en" ? "English" : "French";
              return (
                <div key={l}>
                  <label>
                    {lang} title
                    <input
                      lang={l}
                      maxLength={16000}
                      required
                      value={d.title[l]}
                      onChange={(e) =>
                        change({ title: { ...d.title, [l]: e.target.value } })
                      }
                    />
                  </label>
                  {field && (
                    <label>
                      {lang} {field}
                      <textarea
                        lang={l}
                        rows={field === "body" ? 10 : 4}
                        required
                        maxLength={16000}
                        value={d[field]?.[l] ?? ""}
                        onChange={(e) =>
                          change({
                            [field]: {
                              en: "",
                              fr: "",
                              ...d[field],
                              [l]: e.target.value,
                            },
                          })
                        }
                      />
                    </label>
                  )}
                </div>
              );
            })}
          </div>
          <p>Plain text only. Do not include HTML or personal information.</p>
        </section>
        <section className="card">
          <h2>Relationships</h2>
          <p>
            Choose exact revisions. Draft dependencies must be published before
            dependent material can go live.
          </p>
          {d.kind === "topic" && (
            <Picker
              {...props}
              kind="chapter"
              title="Chapter"
              max={1}
              value={d.chapter ? [d.chapter] : []}
              change={(v) => change({ chapter: v[0] })}
            />
          )}
          {["lesson", "concept"].includes(d.kind) && (
            <>
              <Picker
                {...props}
                kind="topic"
                title="Topic"
                max={1}
                value={d.topic ? [d.topic] : []}
                change={(v) => change({ topic: v[0] })}
              />
              {d.topic && <ChapterPin access={access} topic={d.topic} />}
            </>
          )}
          {d.kind === "lesson" && (
            <Picker
              {...props}
              kind="concept"
              title="Concepts"
              max={64}
              value={d.concepts ?? []}
              change={(v) => change({ concepts: v })}
            />
          )}
          {d.kind === "concept" && (
            <Picker
              {...props}
              kind="concept"
              title="Prerequisites (optional)"
              max={64}
              value={d.prerequisites ?? []}
              change={(v) => change({ prerequisites: v })}
            />
          )}
          <Picker
            {...props}
            kind="source"
            title="Sources"
            max={32}
            value={d.sources}
            change={(v) => change({ sources: v })}
          />
        </section>
        <Evidence d={d} change={change} />
        {issue && <Notice>{issue}</Notice>}
        {valid && (
          <p className="badge" role="status">
            Draft structure and references validated. No publication decision
            made.
          </p>
        )}
        <div className="row flex-wrap mt-4">
          <button
            type="button"
            onClick={() => (d === initial ? close() : ask(true))}
          >
            Cancel
          </button>
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={() => update(true)}>
              <Check size={16} />
              Validate draft
            </button>
            <button className="primary">
              <Save size={16} />
              {mutation.isPending ? "Working…" : "Save draft"}
            </button>
          </div>
        </div>
      </fieldset>
      {confirm && (
        <Confirm
          title="Discard unsaved changes?"
          detail="The saved revision will remain unchanged."
          action="Discard"
          close={() => ask(false)}
          confirm={close}
        />
      )}
    </form>
  );
}

export type Metadata = Pick<
  Draft,
  | "reuse"
  | "rights_record"
  | "review_due"
  | "verified_on"
  | "effective_from"
  | "effective_until"
>;
export function Evidence({
  d,
  change,
  specification = false,
  source = false,
}: {
  d: Omit<Metadata, "reuse"> & { reuse: Metadata["reuse"] | "link_only" };
  source?: boolean;
  change: (p: Partial<Metadata>) => void;
  specification?: boolean;
}) {
  return (
    <section className="card">
      <h2>Evidence and dates</h2>
      <p>
        Leave verification blank and rights pending until evidence has been
        checked for this revision.
      </p>
      <div className="languages">
        <label>
          Reuse
          <select
            value={d.reuse}
            onChange={(e) =>
              change({ reuse: e.target.value as Draft["reuse"] })
            }
          >
            {[
              "pending",
              "original",
              "licensed",
              ...(source ? ["link_only"] : []),
            ].map((r) => (
              <option value={r} key={r}>
                {label(r)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Rights record
          <input
            value={d.rights_record ?? ""}
            onChange={(e) => change({ rights_record: e.target.value || null })}
          />
        </label>
        {(
          [
            "review_due",
            "verified_on",
            "effective_from",
            "effective_until",
          ] as const
        ).map((key) => (
          <label key={key}>
            {label(key)}
            {key === "review_due" ? " (required)" : ""}
            <input
              type="date"
              required={
                key === "review_due" ||
                (specification && key === "effective_from")
              }
              value={d[key] ?? ""}
              onChange={(e) => change({ [key]: e.target.value || null })}
            />
          </label>
        ))}
      </div>
    </section>
  );
}
