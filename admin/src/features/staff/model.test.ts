import { expect, it } from "vitest";
import { display, range, stamp } from "./model";
it("distinguishes missing and withheld metrics from zero", () => {
  expect([
    display(null),
    display("suppressed"),
    display(0),
    stamp(null),
  ]).toEqual(["Unavailable", "Suppressed", "0", "Unavailable"]);
});
it("defaults to thirty UTC dates", () => {
  expect(range(new Date("2026-01-01T01:00:00+04:00"))).toEqual({
    start: "2025-12-02",
    end: "2025-12-31",
  });
});
