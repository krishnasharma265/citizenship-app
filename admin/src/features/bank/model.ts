import { z } from "zod";
import { pin, pair, states } from "../learning/model";
export const levels = ["introductory", "intermediate", "advanced"] as const;
export const formats = ["multiple_choice", "true_false"] as const;
export const languages = ["en", "fr"] as const;
export type Pool = "practice" | "mock";
export const blankText = () => ({ en: "", fr: "" });
export const binary = () => [
  { key: "true", label: { en: "True", fr: "Vrai" } },
  { key: "false", label: { en: "False", fr: "Faux" } },
];
export const option = () => ({
  key: "o-" + crypto.randomUUID(),
  label: blankText(),
});
const evidence = pin.extend({
  position: z.number().int().positive(),
  reuse: z.enum(["pending", "licensed", "original"]),
  rights_record: z.string().nullable(),
  verified_on: z.iso.date().nullable(),
  review_due: z.iso.date(),
  effective_from: z.iso.date().nullable(),
  effective_until: z.iso.date().nullable(),
  sources: z.array(pin).min(1).max(32),
});
const initial = {
  position: 1,
  rights_record: null,
  verified_on: null,
  review_due: "",
  effective_from: null,
  effective_until: null,
  sources: [],
  reuse: "pending" as const,
};
const question = evidence.extend({
  kind: z.literal("question"),
  pool: z.enum(["practice", "mock"]),
  difficulty: z.enum(levels),
  format: z.enum(formats),
  concepts: z.array(pin).min(1).max(64),
  prompt: pair,
  explanation: pair,
  correct: z.string(),
  options: z
    .array(z.object({ key: z.string(), label: pair }))
    .min(2)
    .max(8),
});
export type Question = z.infer<typeof question>;
export const fresh = (pool: Pool): Question => ({
  ...initial,
  kind: "question",
  pool,
  revision: 1,
  key: "",
  difficulty: "introductory",
  format: "multiple_choice",
  concepts: [],
  prompt: blankText(),
  explanation: blankText(),
  correct: "",
  options: [option(), option()],
});
const summary = z.object({
  author: z.uuid(),
  state: z.enum(states),
  version: z.number(),
});
export const questionDetail = summary.extend({
  document: question,
  state: z.string(),
});
const counts = z.record(z.string(), z.number());
export const inventory = z.object({
  items: z.array(
    summary.extend({
      id: z.uuid(),
      key: z.string(),
      revision: z.number(),
      latest: z.number(),
      visible: z.boolean(),
      prompt: pair,
      format: z.enum(formats),
      difficulty: z.enum(levels),
    }),
  ),
  more: z.boolean(),
  total: z.number(),
  eligible: z.number(),
  languages: counts,
  chapters: z.number(),
  topics: z.number(),
  states: counts,
  difficulty: counts,
  formats: counts,
  eligible_formats: counts,
});
const positive = z.number().int().positive().max(2147483647);
const rules = z.object({
  count: positive,
  duration_seconds: positive,
  threshold: positive,
  languages: z.array(z.enum(languages)).min(1),
  formats: z.array(z.enum(formats)).min(1),
  policy: z.literal("distinct_random_mock"),
  effective_from: z.iso.date(),
  effective_until: z.iso.date().nullable(),
});
const proposal = evidence.extend({
  ...rules.shape,
  kind: z.literal("specification"),
  key: z.literal("canada-mock"),
});
export const specifications = z.object({
  baseline: rules.extend({
    revision: positive,
    sources: z.array(z.string()),
    status: z.literal("published"),
  }),
  inventory: counts,
  latest: positive,
  more: z.boolean(),
  items: z.array(summary.extend({ id: z.uuid(), document: proposal })),
});
export type Proposal = z.infer<typeof proposal>;
export type Specs = z.infer<typeof specifications>;
export const propose = (s: Specs): Proposal => {
  const {
    count,
    duration_seconds,
    threshold,
    languages,
    formats,
    policy,
    effective_from,
    effective_until,
  } = s.baseline;
  return {
    ...initial,
    kind: "specification",
    key: "canada-mock",
    revision: s.latest + 1,
    count,
    duration_seconds,
    threshold,
    languages,
    formats,
    policy,
    effective_from,
    effective_until,
  };
};
export function next<T extends Proposal | Question>(d: T): T {
  return {
    ...d,
    revision: d.revision + 1,
    verified_on: null,
    rights_record: null,
    reuse: "pending",
  };
}
export const available = (counts: Record<string, number>, types: string[]) =>
  types.reduce((a, b) => a + (counts[b] ?? 0), 0);
export function validate(d: Question | Proposal) {
  if (!d.sources.length) return "Select at least one source revision.";
  if (
    d.effective_until &&
    (!d.effective_from || d.effective_from >= d.effective_until)
  )
    return "Check the effective date range.";
  if (d.verified_on && d.verified_on >= d.review_due)
    return "Review must follow verification.";
  if (d.kind === "question") {
    if (!d.concepts.length)
      return "Choose a concept to associate a topic and chapter.";
    if (!d.options.some((o) => o.key === d.correct))
      return "Mark one correct answer.";
    for (const l of languages)
      if (
        new Set(d.options.map((o) => o.label[l].trim().toLowerCase())).size !==
        d.options.length
      )
        return "Answer labels must be distinct in both languages.";
    if (
      d.format === "true_false" &&
      !binary().every((b) =>
        d.options.some(
          (o) =>
            o.key === b.key &&
            o.label.en === b.label.en &&
            o.label.fr === b.label.fr,
        ),
      )
    )
      return "Use the standard true and false choices.";
  } else {
    if (!d.languages.length || !d.formats.length)
      return "Select languages and question types.";
    if (d.threshold > d.count)
      return "Passing threshold cannot exceed question count.";
    if (d.review_due <= d.effective_from)
      return "Review must be due after the effective start.";
  }
  const parsed = (d.kind === "question" ? question : proposal).safeParse(d);
  if (!parsed.success)
    return (
      "Check " +
      parsed.error.issues[0].path.join(".") +
      ". Use valid values and bilingual plain text."
    );
}
