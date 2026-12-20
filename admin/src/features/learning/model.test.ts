import { expect, it } from "vitest";
import { blank, validate } from "./model";
const pin = { key: "source", revision: 1 };
const text = { en: "Title", fr: "Titre" };
const lesson = {
  ...blank("lesson"),
  title: text,
  key: "lesson",
  review_due: "2027-02-01",
  sources: [pin],
  body: text,
  topic: { ...pin, key: "topic" },
  concepts: [{ ...pin, key: "idea" }],
};
it("requires both plain text translations and exact references", () => {
  expect(validate(lesson)).toBeUndefined();
  for (const body of [
    { ...text, en: " " },
    { ...text, fr: "<img onerror=x>" },
  ])
    expect(validate({ ...lesson, body })).toBeTruthy();
  expect(validate({ ...lesson, concepts: [] })).toBeTruthy();
  expect(validate({ ...lesson, sources: [] })).toBeTruthy();
});
it("rejects invalid dates and repeated or self pins", () => {
  expect(validate({ ...lesson, effective_until: "2027-01-01" })).toBeTruthy();
  expect(validate({ ...lesson, verified_on: lesson.review_due })).toBeTruthy();
  expect(validate({ ...lesson, sources: [pin, pin] })).toBeTruthy();
  expect(validate({ ...lesson, key: "idea" })).toBeTruthy();
});
