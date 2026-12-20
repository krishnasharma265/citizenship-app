import { it, expect } from "vitest";
import { csvCell } from "./model";
it("neutralizes spreadsheet formulas including leading whitespace", () => {
  for (const text of [
    "=SUM(A1)",
    "  +3",
    "-2",
    "@cmd",
    "\r=cmd",
    "\ttext",
    "＝123",
  ])
    expect(csvCell(text).startsWith("\"'")).toBe(true);
});
it("quotes commas, quotes, French text and newlines as a single cell", () => {
  expect(csvCell('Été, "A"\nB')).toBe('"Été, ""A""\nB"');
});
