import { z } from "zod";
import { states } from "../learning/model";
const record = z.record(z.string(), z.unknown());
const pin = z.object({ id: z.uuid(), key: z.string(), revision: z.number() });
const role = z.uuid().nullable();
export const queue = z.object({
  more: z.boolean(),
  items: z.array(
    pin.extend({
      kind: z.string(),
      state: z.enum(states),
      due: z.string(),
      reviewer: role,
    }),
  ),
});
export const dossier = z.object({
  id: z.uuid(),
  author: z.uuid(),
  reviewer: role,
  state: z.enum(states),
  version: z.number(),
  document: record,
  previous: record.nullable(),
  blockers: z.array(z.string()),
  links: z.array(
    pin.extend({ visible: z.boolean(), source: record.nullable() }),
  ),
  history: z.array(
    z.object({
      at: z.string(),
      actor: z.uuid(),
      action: z.string(),
      reason: z.string(),
      comment: z.string().nullable(),
      outcome: z.string().nullable(),
      bilingual: z.boolean().nullable(),
    }),
  ),
});
export type Detail = z.infer<typeof dossier>;
export const issues: Record<string, string> = {
  source_reverification_required:
    "A pinned source needs a new revision with current verification and usage evidence.",
  missing_verification_record: "Provide a supporting verification record.",
  missing_usage_terms:
    "Record attribution requirements and usage restrictions.",
  noncurrent_source:
    "Choose current legislation or administrative guidance. Proposed and historical sources cannot be published.",
  legislative_scope_required:
    "Legislation requires a legal reference and effective start date.",
  guide_category_required: "Choose a guidance category.",
  specification_activation_disabled:
    "Exam rule approval and activation are disabled.",
  verification_or_rights_missing: "Evidence checks are incomplete.",
  verification_outdated: "Check the verification date and review deadline.",
  outside_effective_dates:
    "The revision is outside its effective period or lacks a required start date.",
  missing_license: "A reuse decision and rights record are required.",
  unavailable_dependency:
    "A pinned dependency is unavailable. Check its publication and dates.",
  obsolete_revision: "A newer revision exists. Review that revision instead.",
  test_inventory_only: "Test material cannot be published here.",
  independent_review_required: "An independent reviewer is required.",
  bilingual_review_required: "Confirm both languages before approval.",
};
export function fields(value: unknown, path = ""): Record<string, string> {
  if (value !== null && typeof value === "object") {
    const data = value as Record<string, unknown>;
    if (typeof data.en === "string" && typeof data.fr === "string")
      return { [path + ".en"]: data.en, [path + ".fr"]: data.fr };
    return Object.assign(
      {},
      ...Object.entries(data).map(([key, v]) =>
        fields(v, path ? path + "." + key : key),
      ),
    );
  }
  return { [path]: value === null ? "—" : String(value) };
}
export function choices(
  d: Pick<Detail, "state" | "blockers" | "author">,
  user: string,
) {
  if (d.state === "published") return ["withdraw"];
  if (d.author === user || !["approved", "in_review"].includes(d.state))
    return [];
  const pending = d.state === "in_review";
  return [
    ...(d.blockers.length ? [] : [pending ? "approve" : "publish"]),
    ...(pending ? ["comment"] : []),
    "correct",
    "reject",
  ];
}
