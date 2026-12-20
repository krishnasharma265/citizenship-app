import { expect, it } from "vitest";
import { official, fresh, revise, validate } from "./model";
it("rejects unsafe schemes, credentials and lookalike hosts", () => {
  for (const url of [
    "javascript:alert(1)",
    "https://www.canada.ca@evil.ca",
    "https://www.canada.ca.evil.ca",
    "https://localhost",
    "https://www.canada.ca/\nfoo",
  ])
    expect(official(url)).toBe(false);
  expect(official("https://laws-lois.justice.gc.ca/eng/")).toBe(true);
});
it("preserves keys and clears evidence when revising", () => {
  const d = {
    ...fresh("source"),
    key: "example",
    verified_on: "2026-12-18",
    rights_record: "fixture",
  };
  expect(revise(d)).toMatchObject({
    key: "example",
    revision: 2,
    reuse: "pending",
    verified_on: null,
    rights_record: null,
    evidence: null,
  });
});
it("blocks incomplete guidance and missing source pins", () => {
  expect(validate(fresh("guide"))).toMatch(/HTTPS/);
  expect(validate(fresh("rule"))).toMatch(/source/);
});
