import { z } from "zod";
import { Problem } from "../../core/api";
import type { Staff, Session } from "../auth/session";
export type Access = { staff: Staff; auth: Session };
export const kinds = ["chapter", "topic", "concept", "lesson"] as const;
export type Kind = (typeof kinds)[number];
export const states = [
  "draft",
  "in_review",
  "approved",
  "published",
  "withdrawn",
  "rejected",
  "superseded",
] as const;
export const label = (s: string) =>
  s[0].toUpperCase() + s.slice(1).replace("_", " ");
const text = z
  .string()
  .trim()
  .min(1)
  .max(16000)
  .regex(/^[^<>]+$/)
  .refine((s) => !s.includes("\0"));
export const pair = z.object({ en: text, fr: text });
export const pin = z.object({
  key: z.string().regex(/^[a-z][a-z0-9_-]{0,79}$/),
  revision: z.number().int().positive(),
});
export type Pin = z.infer<typeof pin>;
export const name = (p: Pin) => p.key + " · r" + p.revision;
export const ref = (p: Pin) => ({ key: p.key, revision: p.revision });
const item = pin.extend({
  id: z.uuid(),
  latest: z.number(),
  version: z.number(),
  author: z.uuid(),
  state: z.enum(states),
  visible: z.boolean(),
  review_due: z.string(),
  dependents: z.number(),
  position: z.number(),
  title: pair,
  chapter: pin.nullable(),
  topic: pin.nullable(),
});
export type Row = z.infer<typeof item>;
export const index = z.object({ items: z.array(item), more: z.boolean() });
const doc = pin.extend({
  kind: z.enum(kinds),
  position: z.number().int().min(1).max(1000000),
  title: pair,
  description: pair.nullish(),
  body: pair.optional(),
  topic: pin.optional(),
  chapter: pin.optional(),
  concepts: z.array(pin).optional(),
  prerequisites: z.array(pin).optional(),
  sources: z.array(pin).min(1).max(32),
  reuse: z.enum(["pending", "licensed", "original"]),
  rights_record: text.nullable(),
  review_due: z.iso.date(),
  verified_on: z.iso.date().nullable(),
  effective_from: z.iso.date().nullable(),
  effective_until: z.iso.date().nullable(),
});
export type Draft = z.infer<typeof doc>;
export const detail = z.object({
  document: doc,
  version: z.number(),
  author: z.uuid(),
  state: z.string(),
});
export const action = z.object({ state: z.string(), version: z.number() });
export const imported = z.object({
  items: z
    .array(
      z.object({
        id: z.uuid(),
        key: z.string(),
        result: z.enum(["created", "unchanged"]),
      }),
    )
    .length(1),
});
export const blank = (kind: Kind): Draft => ({
  kind,
  key: "",
  revision: 1,
  title: { en: "", fr: "" },
  position: 1,
  reuse: "pending",
  rights_record: null,
  review_due: "",
  effective_from: null,
  effective_until: null,
  verified_on: null,
  sources: [],
  ...(kind === "concept"
    ? { prerequisites: [], description: { en: "", fr: "" } }
    : {}),
  ...(kind === "lesson" ? { concepts: [], body: { en: "", fr: "" } } : {}),
});
export function validate(d: Draft) {
  if (!d.sources.length) return "Choose at least one source revision.";
  if (d.kind === "topic" && !d.chapter) return "Choose a chapter.";
  if (["lesson", "concept"].includes(d.kind) && !d.topic)
    return "Choose a topic.";
  if (d.kind === "lesson" && (!d.concepts?.length || !d.body))
    return "Select at least one concept and enter both lesson texts.";
  if (d.kind === "concept" && !d.description)
    return "Provide both concept descriptions.";
  if (
    d.effective_until &&
    (!d.effective_from || d.effective_from >= d.effective_until)
  )
    return "The end date must follow the start date.";
  if (d.verified_on && d.review_due <= d.verified_on)
    return "Review must be due after verification.";
  const result = doc.safeParse(d);
  if (!result.success)
    return (
      "Check " +
      result.error.issues[0].path.join(".") +
      ". Use plain text, valid dates and a lowercase key."
    );
  const keys = [
    ...d.sources,
    ...(d.concepts ?? []),
    ...(d.prerequisites ?? []),
    ...(d.chapter ? [d.chapter] : []),
    ...(d.topic ? [d.topic] : []),
  ].map((x) => x.key);
  if (keys.includes(d.key) || new Set(keys).size !== keys.length)
    return "Remove duplicate or self references.";
}
export function message(e: unknown) {
  if (!(e instanceof Problem)) return "Unable to complete the request.";
  const codes: Record<string, string> = {
    insufficient_mock_inventory:
      "Not enough eligible mock questions. Check the selected formats.",
    expired_specification: "The proposal has expired. Create a new revision.",
    retry_write: "Session renewed. Check the revision and try again.",
    revision_conflict:
      "This revision already exists. Reload the latest version.",
    revision_sequence:
      "The revision number is out of date. Reload the history.",
    identity_conflict: "That key belongs to another content type.",
    invalid_reference:
      "Check that each dependency exists and has the required type.",
    prerequisite_cycle: "These prerequisites create a cycle.",
    stale_version: "Someone changed this revision. Reload before continuing.",
    invalid_transition: "This revision no longer permits that action.",
    invalid_input: "Check all fields and pinned references.",
    test_inventory_only:
      "Synthetic material is restricted to the test environment.",
  };
  return (
    codes[e.code ?? ""] ??
    (e.status === 0
      ? "Connection lost. Check history before retrying a save."
      : e.message)
  );
}
