import { it, expect } from "vitest";
import {
  available,
  binary,
  fresh,
  next,
  validate,
  type Proposal,
} from "./model";
const text = { en: "Test", fr: "Essai" };
const sources = [{ key: "official", revision: 1 }];
const meta = {
  review_due: "2028-01-01",
  sources,
  rights_record: "test",
  verified_on: "2027-01-01",
};
const question = {
  ...fresh("mock"),
  ...meta,
  format: "true_false" as const,
  options: binary(),
  correct: "true",
  key: "fixture",
  prompt: text,
  explanation: text,
  concepts: [{ key: "concept", revision: 1 }],
};
it("validates both translations, choice identity and explanation safety", () => {
  expect(validate(question)).toBeUndefined();
  for (const override of [
    { correct: "bad" },
    { options: [binary()[0], binary()[0]] },
    { explanation: { en: "test", fr: " " } },
    { sources: [] },
    { concepts: [] },
    { prompt: { en: "<b>", fr: "OK" } },
  ])
    expect(validate({ ...question, ...override })).toBeTruthy();
  expect(next(question)).toMatchObject({
    revision: 2,
    pool: "mock",
    verified_on: null,
    reuse: "pending",
    rights_record: null,
  });
});
it("counts only selected formats and rejects inconsistent rules", () => {
  expect(
    available({ multiple_choice: 3, true_false: 9 }, ["multiple_choice"]),
  ).toBe(3);
  const proposal: Proposal = {
    ...meta,
    kind: "specification",
    key: "canada-mock",
    position: 1,
    revision: 2,
    reuse: "pending",
    count: 10,
    threshold: 8,
    duration_seconds: 900,
    formats: ["true_false"],
    languages: ["fr"],
    policy: "distinct_random_mock",
    effective_from: "2027-01-01",
    effective_until: null,
  };
  expect(validate(proposal)).toBeUndefined();
  for (const extra of [
    { threshold: 11 },
    { count: 0 },
    { languages: [] },
    { formats: [] },
    { duration_seconds: -1 },
    { effective_until: "2026-01-01" },
  ])
    expect(validate({ ...proposal, ...extra })).toBeTruthy();
});
