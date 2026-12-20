import { z } from "zod";
import { pair, pin, states } from "../learning/model";
export const kinds = {
  source: "Official sources",
  rule: "Citizenship requirements",
  guide: "Guidance and roadmaps",
};
export type Kind = keyof typeof kinds;
export const classes = [
  "legislation",
  "administrative",
  "proposed",
  "historical",
];
export const categories = [
  "requirements",
  "application",
  "documents",
  "examination",
];
export const legalIndex = z.object({
  more: z.boolean(),
  items: z.array(
    pin.extend({
      id: z.uuid(),
      latest: z.number(),
      title: pair,
      classification: z.string().nullable(),
      status: z.string(),
      state: z.enum(states),
      due: z.string(),
      reviewer: z.uuid().nullable(),
    }),
  ),
});
export const impact = z.object({
  more: z.boolean(),
  items: z.array(
    pin.extend({
      id: z.uuid(),
      kind: z.string(),
      state: z.enum(states),
      visible: z.boolean(),
    }),
  ),
});
const optional = z.string().nullable();
const base = pin.extend({
  position: z.number(),
  reuse: z.enum(["pending", "licensed", "original", "link_only"]),
  review_due: z.string(),
  verified_on: optional,
  effective_from: optional,
  effective_until: optional,
  rights_record: optional,
  evidence: z
    .object({
      verification_record: optional,
      attribution: optional,
      restrictions: optional,
    })
    .nullable(),
});
const step = z.object({
  instruction: pair,
  checklist: z.array(pair),
  handoff: z.string(),
});
export const document = z.discriminatedUnion("kind", [
  base.extend({
    kind: z.literal("source"),
    title: pair,
    authority: pair,
    url: z.string(),
    locator: z.string(),
    legal_reference: optional,
    classification: optional,
  }),
  base.extend({
    kind: z.literal("rule"),
    legal_reference: z.string(),
    statement: pair,
    sources: z.array(pin),
  }),
  base.extend({
    kind: z.literal("guide"),
    category: optional,
    title: pair,
    disclaimer: pair,
    sources: z.array(pin),
    steps: z.array(step),
  }),
]);
export type Draft = z.infer<typeof document>;
export const blank = () => ({ en: "", fr: "" });
export const newStep = () => ({
  instruction: blank(),
  checklist: [blank()],
  handoff: "",
});
const reset = {
  reuse: "pending" as const,
  rights_record: null,
  evidence: null,
  verified_on: null,
  review_due: "",
};
export function fresh(kind: Kind): Draft {
  const common = {
    ...reset,
    key: "",
    revision: 1,
    position: 1,
    effective_from: null,
    effective_until: null,
  };
  if (kind === "source")
    return {
      ...common,
      kind,
      title: blank(),
      authority: blank(),
      url: "",
      locator: "",
      legal_reference: null,
      classification: null,
    };
  if (kind === "rule")
    return {
      ...common,
      kind,
      statement: blank(),
      legal_reference: "",
      sources: [],
    };
  return {
    ...common,
    kind,
    title: blank(),
    disclaimer: blank(),
    category: null,
    sources: [],
    steps: [newStep()],
  };
}
export function revise(d: Draft): Draft {
  return { ...d, ...reset, revision: d.revision + 1 };
}
export function official(url: string) {
  return (
    /^https:\/\/(www\.canada\.ca|laws-lois\.justice\.gc\.ca|(?:www\.)?ircc\.canada\.ca)(?:[/?#]|$)/.test(
      url,
    ) &&
    !/[<>\\\s]/.test(url) &&
    ![...url].some((c) => c.charCodeAt(0) < 32 || c.charCodeAt(0) === 127)
  );
}
export function validate(d: Draft) {
  if (
    d.kind === "source"
      ? !official(d.url)
      : d.kind === "guide" && d.steps.some((s) => !official(s.handoff))
  )
    return "Use an approved Canadian government HTTPS URL.";
  if (d.kind !== "source" && !d.sources.length)
    return "Choose at least one official source revision.";
  if (
    !document.safeParse(d).success ||
    !d.review_due ||
    /[<>]/.test(JSON.stringify(d))
  )
    return "Check the stable key, English and French text, review deadline and plain text fields.";
}
