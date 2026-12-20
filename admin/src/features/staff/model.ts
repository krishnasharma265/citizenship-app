import { z } from "zod";
import { Problem } from "../../core/api";
export const roles = [
  "learner",
  "administrator",
  "editor",
  "reviewer",
  "auditor",
];
export const staffRoles = roles.slice(2);
export const statuses = ["pending", "active", "suspended", "closing"];
const optional = z.string().nullable();
const account = z.object({
  id: z.uuid(),
  role: z.string(),
  version: z.number(),
  registered_at: optional,
  closing_at: optional,
  verified: z.boolean(),
  status: z.string(),
});
export const directory = z.object({
  items: z.array(account),
  more: z.boolean(),
});
export const detail = account.extend({
  sessions: z.array(z.object({ id: z.uuid(), created: z.string() })),
  more: z.boolean(),
});
export const decision = z.object({ outcome: z.string() });
const numbers = z.record(
  z.string(),
  z.union([z.number(), z.literal("suppressed"), z.null()]),
);
export const analytics = z.object({
  as_of: z.string(),
  days: z.number(),
  metrics: numbers,
  inventory: numbers,
  backlog: numbers,
  imports: numbers,
  trend: z.array(z.object({ date: z.string(), registrations: z.number() })),
  backend: z.string(),
  database: z.string(),
  worker: optional,
});
export const events = z.object({
  more: z.boolean(),
  items: z.array(
    z.object({
      at: z.string(),
      actor: z.uuid(),
      request_id: optional,
      action: z.string(),
      resource: z.string(),
      outcome: optional,
      previous: optional,
      reason: z.string(),
      event: z.string(),
    }),
  ),
});
export const exported = z.object({
  csv: z.string(),
  rows: z.number(),
  more: z.boolean(),
});
export function readable(k: string) {
  return (
    k.charAt(0).toUpperCase() +
    k.slice(1).replaceAll("_", " ").replace(" pct", " (%)")
  );
}
export function display(v: string | number | null | undefined) {
  return v == null
    ? "Unavailable"
    : v === "suppressed"
      ? "Suppressed"
      : String(v);
}
export function stamp(d: string | null) {
  return d
    ? new Date(d).toISOString().slice(0, 19).replace("T", " ") + " UTC"
    : "Unavailable";
}
export function message(err: unknown) {
  if (!(err instanceof Problem)) return "Request failed.";
  const reasons: Record<string, string> = {
    fresh_login_required:
      "Sign out and sign in again. This action requires a login within ten minutes.",
    protected_account: "Administrator accounts are protected.",
    invalid_window: "Use up to 90 UTC dates ending today or earlier.",
    role_restricted:
      "Only verified staff with MFA may change between staff roles.",
    stale_version: "Account changed. Reload and review before acting.",
    not_found: "This account or session is no longer available.",
    invalid_input: "Check dates, UUIDs and filter values.",
    retry_write: "Session refreshed. Verify the outcome before retrying.",
  };
  return reasons[err.code ?? ""] ?? err.message;
}
export function range(now: Date) {
  return {
    start: new Date(now.getTime() - 29 * 86400000).toISOString().slice(0, 10),
    end: now.toISOString().slice(0, 10),
  };
}
