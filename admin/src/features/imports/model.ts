import { z } from "zod";
import { Problem } from "../../core/api";
export const choices = {
  mixed: "Mixed content",
  source: "Official sources",
  chapter: "Chapters",
  topic: "Topics",
  concept: "Concepts",
  lesson: "Lessons",
  practice: "Practice questions",
  mock: "Mock questions",
  guide: "Citizenship guidance and checklists",
};
export const policies = {
  create: "Create new keys only",
  skip: "Create new and skip existing",
  revise: "Create new and append explicit revisions",
};
export const metrics = {
  total: "Total",
  valid: "Valid",
  invalid: "Invalid",
  duplicates: "Duplicates",
  creations: "New drafts",
  revisions: "Revisions",
  skipped: "Skipped",
  missing: "Missing pins",
  warnings: "Warnings",
};
const count = z.number().int().nonnegative();
const row = z.object({
  record: count,
  key: z.string(),
  revision: count.optional(),
  operation: z.string(),
  errors: z.array(z.string()),
  warnings: z.array(z.string()),
});
export const receipt = z.object({
  id: z.uuid(),
  at: z.string(),
  request_id: z.string(),
  checksum: z.string(),
  schema_version: z.literal(1),
  content_type: z.string(),
  policy: z.string(),
  file_format: z.string(),
  outcome: z.enum(["validated", "invalid", "completed", "failed", "stale"]),
  total: count,
  valid: count,
  invalid: count,
  duplicates: count,
  creations: count,
  revisions: count,
  skipped: count,
  missing: count,
  warnings: count,
  records: z.array(row).optional(),
  items: z
    .array(z.object({ id: z.uuid(), key: z.string(), revision: count }))
    .optional(),
  code: z.string().optional(),
});
export const history = z.object({ items: z.array(receipt), more: z.boolean() });
export type Receipt = z.infer<typeof receipt>;
export function csvCell(text: string) {
  const safe = /^\s*[=+@\-＝＋－＠]|^[\t\r\n]/u.test(text) ? "'" + text : text;
  return '"' + safe.replaceAll('"', '""') + '"';
}
export function report(data: Receipt) {
  return [
    ["Record", "Key", "Revision", "Operation", "Errors", "Warnings"],
    ...(data.records ?? []).map((r) => [
      String(r.record),
      r.key,
      String(r.revision ?? ""),
      r.operation,
      r.errors.join(" | "),
      r.warnings.join(" | "),
    ]),
  ]
    .map((line) => line.map(csvCell).join(","))
    .join("\r\n");
}
export function download(data: Receipt) {
  const url = URL.createObjectURL(
    new Blob(["\uFEFF", report(data)], { type: "text/csv;charset=utf-8" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = "validation-" + data.id + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export function failure(error: unknown) {
  const messages: Record<string, string> = {
    invalid_file_type: "Choose JSON or CSV with its matching file extension.",
    expected_v1_bundle: "Use schema_version 1 with an items array.",
    malformed_file:
      "Check UTF-8, JSON syntax, repeated properties or CSV quoting.",
    invalid_csv_header: "Use the exact CSV header from the v1 template.",
    record_limit: "Split the upload into at most 500 records per batch.",
    file_too_large: "Choose a file no larger than 2 MiB.",
    empty_import: "Supply at least one record.",
    confirmation_mismatch: "The preview no longer matches. Validate again.",
    dependency_limit: "Reduce the number of linked records.",
    retry_write: "Session renewed. Check history before retrying.",
  };
  return error instanceof Problem
    ? (messages[error.code ?? ""] ?? error.message)
    : "Check the import history before retrying.";
}
