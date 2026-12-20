import { expect, it } from "vitest";
import { choices, fields } from "./model";
it("requires independent review and shows only eligible decisions", () => {
  const d = { author: "a", state: "in_review" as const, blockers: [] };
  expect(choices(d, "a")).toEqual([]);
  expect(choices(d, "b")).toContain("approve");
  expect(choices({ ...d, state: "approved" }, "b")).toContain("publish");
  expect(
    choices({ ...d, state: "approved", blockers: ["obsolete_revision"] }, "b"),
  ).not.toContain("publish");
});
it("keeps nested translated fields separate and preserves literal text", () => {
  expect(
    fields({ steps: [{ instruction: { en: "<script>", fr: "Texte" } }] }),
  ).toEqual({
    "steps.0.instruction.en": "<script>",
    "steps.0.instruction.fr": "Texte",
  });
});
