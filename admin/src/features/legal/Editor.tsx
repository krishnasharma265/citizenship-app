import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Confirm, Notice } from "../../ui/shared";
import { type Access, imported, label, message } from "../learning/model";
import { Evidence } from "../learning/Editor";
import { Picker } from "../learning/Parts";
import { Comparison } from "../review/Review";
import {
  blank,
  categories,
  classes,
  kinds,
  newStep,
  validate,
  type Draft,
} from "./model";
type Pair = ReturnType<typeof blank>;
function Languages({
  title,
  pair,
  set,
}: {
  title: string;
  pair: Pair;
  set: (v: Pair) => void;
}) {
  return (
    <div className="languages">
      {(["en", "fr"] as const).map((lang) => (
        <label key={lang}>
          {lang === "en" ? "English" : "French"} {title}
          <textarea
            lang={lang}
            required
            value={pair[lang]}
            onChange={(e) => set({ ...pair, [lang]: e.target.value })}
          />
        </label>
      ))}
    </div>
  );
}
export default function Editor({
  initial,
  access,
  close,
  saved,
}: {
  initial: Draft;
  access: Access;
  close: () => void;
  saved: (id: string) => void;
}) {
  const [d, set] = useState(initial),
    [preview, show] = useState(false),
    [issue, warn] = useState(""),
    [valid, checked] = useState(false),
    [discard, ask] = useState(false);
  function change(p: Partial<Draft>) {
    set({ ...d, ...p } as Draft);
    warn("");
    checked(false);
  }
  const save = useMutation({
    mutationFn: (dry: boolean) =>
      access.auth.post(
        "admin/content/import",
        imported,
        { schema_version: 1, items: [d] },
        { dry_run: String(dry) },
      ),
    onSuccess: (result, dry) => {
      const item = result.items[0];
      if (item.result === "unchanged")
        warn("This revision already exists. Reload history.");
      else if (dry) checked(true);
      else saved(item.id);
    },
    onError: (e) => warn(message(e)),
  });
  function submit(dry: boolean) {
    const error = validate(d);
    warn(error ?? "");
    if (!error) save.mutate(dry);
  }
  const ev = d.evidence ?? {
    verification_record: null,
    attribution: null,
    restrictions: null,
  };
  return (
    <form
      className="author"
      onSubmit={(e) => {
        e.preventDefault();
        submit(false);
      }}
    >
      <div className="row mb-4">
        <h1>
          {kinds[d.kind]} · r{d.revision}
        </h1>
        <button type="button" onClick={() => show(!preview)}>
          {preview ? "Hide preview" : "Preview"}
        </button>
      </div>
      {preview && (
        <section className="card preview">
          <h2>Bilingual preview</h2>
          <Comparison doc={d} />
        </section>
      )}
      <fieldset disabled={save.isPending}>
        <section className="card">
          <h2>Revision details</h2>
          <div className="languages">
            <label>
              Stable key
              <input
                required
                readOnly={d.revision > 1}
                value={d.key}
                onChange={(e) => change({ key: e.target.value })}
              />
            </label>
            {d.kind !== "rule" && (
              <label>
                {d.kind === "source"
                  ? "Source classification"
                  : "Guidance category"}
                <select
                  value={
                    (d.kind === "source" ? d.classification : d.category) ?? ""
                  }
                  onChange={(e) =>
                    change(
                      d.kind === "source"
                        ? { classification: e.target.value || null }
                        : { category: e.target.value || null },
                    )
                  }
                >
                  <option value="">Unclassified</option>
                  {(d.kind === "source" ? classes : categories).map((c) => (
                    <option value={c} key={c}>
                      {label(c)}
                    </option>
                  ))}
                </select>
              </label>
            )}
          </div>
          {d.kind === "rule" ? (
            <Languages
              title="statement"
              pair={d.statement}
              set={(statement) => change({ statement })}
            />
          ) : (
            <Languages
              title="title"
              pair={d.title}
              set={(title) => change({ title })}
            />
          )}
          {d.kind === "source" && (
            <>
              <Languages
                title="authority"
                pair={d.authority}
                set={(authority) => change({ authority })}
              />
              <label>
                Official URL
                <input
                  required
                  value={d.url}
                  onChange={(e) => change({ url: e.target.value })}
                />
              </label>
              <label>
                Document locator
                <input
                  required
                  value={d.locator}
                  onChange={(e) => change({ locator: e.target.value })}
                />
              </label>
            </>
          )}
          {d.kind !== "guide" && (
            <label>
              Legislative reference
              <input
                required={d.kind === "rule"}
                value={d.legal_reference ?? ""}
                onChange={(e) =>
                  change({ legal_reference: e.target.value || null })
                }
              />
            </label>
          )}
          {d.kind !== "source" && (
            <Picker
              access={access}
              kind="source"
              title="Exact official references"
              value={d.sources}
              max={32}
              change={(sources) => change({ sources })}
            />
          )}
          {d.kind === "guide" && (
            <Languages
              title="disclaimer"
              pair={d.disclaimer}
              set={(disclaimer) => change({ disclaimer })}
            />
          )}
        </section>
        {d.kind === "guide" && (
          <section className="card">
            <h2>Application roadmap</h2>
            {d.steps.map((step, i) => {
              const patch = (p: Partial<typeof step>) =>
                change({
                  steps: d.steps.map((s, j) => (i === j ? { ...s, ...p } : s)),
                });
              return (
                <fieldset className="compare" key={i}>
                  <legend>Step {i + 1}</legend>
                  <Languages
                    title="instruction"
                    pair={step.instruction}
                    set={(instruction) => patch({ instruction })}
                  />
                  <label>
                    Official handoff URL
                    <input
                      required
                      value={step.handoff}
                      onChange={(e) => patch({ handoff: e.target.value })}
                    />
                  </label>
                  {step.checklist.map((item, j) => (
                    <div key={j}>
                      <Languages
                        title={"checklist item " + (j + 1)}
                        pair={item}
                        set={(v) =>
                          patch({
                            checklist: step.checklist.map((x, k) =>
                              j === k ? v : x,
                            ),
                          })
                        }
                      />
                      {step.checklist.length > 1 && (
                        <button
                          type="button"
                          onClick={() =>
                            patch({
                              checklist: step.checklist.filter(
                                (_, k) => k !== j,
                              ),
                            })
                          }
                        >
                          Remove item {j + 1}
                        </button>
                      )}
                    </div>
                  ))}
                  <div className="flex gap-2 mt-3">
                    <button
                      type="button"
                      disabled={step.checklist.length >= 40}
                      onClick={() =>
                        patch({ checklist: [...step.checklist, blank()] })
                      }
                    >
                      Add checklist item
                    </button>
                    {d.steps.length > 1 && (
                      <button
                        type="button"
                        onClick={() =>
                          change({ steps: d.steps.filter((_, j) => i !== j) })
                        }
                      >
                        Remove step {i + 1}
                      </button>
                    )}
                  </div>
                </fieldset>
              );
            })}
            <button
              type="button"
              disabled={d.steps.length >= 50}
              onClick={() => change({ steps: [...d.steps, newStep()] })}
            >
              Add step
            </button>
          </section>
        )}
        <Evidence d={d} source={d.kind === "source"} change={change} />
        <section className="card">
          <h2>Verification and licensing</h2>
          <p>
            Record evidence references only. Independent review is required. No
            URL is fetched.
          </p>
          {(
            ["verification_record", "attribution", "restrictions"] as const
          ).map((k, i) => (
            <label key={k} className="pt-3">
              {
                [
                  "Supporting verification record",
                  "Attribution requirements",
                  "Usage restrictions",
                ][i]
              }
              <textarea
                value={ev[k] ?? ""}
                onChange={(e) =>
                  change({ evidence: { ...ev, [k]: e.target.value || null } })
                }
              />
            </label>
          ))}
        </section>
        {issue && <Notice>{issue}</Notice>}
        {valid && (
          <p role="status" className="feedback">
            Draft structure and references validated. Review is still required.
          </p>
        )}
        <div className="flex gap-3 flex-wrap">
          <button type="button" onClick={() => ask(true)}>
            Cancel
          </button>
          <button type="button" onClick={() => submit(true)}>
            Validate draft
          </button>
          <button className="primary" type="submit">
            Save draft
          </button>
        </div>
      </fieldset>
      {discard && (
        <Confirm
          title="Discard draft?"
          action="Discard"
          detail="Unsaved changes will be lost."
          close={() => ask(false)}
          confirm={close}
        />
      )}
    </form>
  );
}
