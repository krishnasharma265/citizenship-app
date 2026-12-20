import { z } from "zod";
import { Problem, request } from "../../core/api";

export const loginSchema = z.object({
  email: z.email(),
  password: z.string().min(1).max(256),
  otp: z.string().regex(/^\d{6}$/, "Enter six digits"),
});
export type Login = z.infer<typeof loginSchema>;
const staffSchema = z.object({
  user_id: z.uuid(),
  session_id: z.uuid(),
  role: z.enum(["editor", "reviewer", "auditor", "administrator"]),
  permissions: z.array(z.string()),
});
export type Staff = z.infer<typeof staffSchema>;
const tokens = z.object({ access_token: z.string().min(1) });
const sessions = z.array(
  z.object({ id: z.uuid(), created: z.iso.datetime({ offset: true }) }),
);
type State =
  | { status: "loading" }
  | { status: "guest"; message?: string }
  | { status: "failed"; message: string }
  | { status: "active"; staff: Staff };
const blocked = "cp-admin-signed-out";
const warning =
  "Sign-out could not be confirmed. Clear site cookies before leaving this device.";
const locked = async <T>(fn: () => Promise<T>): Promise<T> =>
  await navigator.locks.request("cp-admin-auth", fn);
async function context() {
  return (
    await request("auth/context", z.object({ csrf_token: z.string().min(1) }))
  ).csrf_token;
}
async function revoke(token: string) {
  await request("auth/session", z.unknown(), {
    method: "DELETE",
    csrf: await context(),
    token,
  });
}
export class Session {
  private token = "";
  private epoch = 0;
  private rotating?: Promise<void>;
  private state: State = { status: "loading" };
  private listeners = new Set<() => void>();
  constructor(
    private clear: () => void,
    private notify: () => void,
  ) {}
  snapshot = () => this.state;
  subscribe = (fn: () => void) => {
    this.listeners.add(fn);
    return () => {
      this.listeners.delete(fn);
    };
  };
  private change(state: State) {
    this.state = state;
    this.listeners.forEach((fn) => fn());
  }
  reset = (message?: string) => {
    this.epoch++;
    this.token = "";
    this.rotating = undefined;
    this.clear();
    this.change({ status: "guest", message });
  };
  private exchange(input?: Login) {
    const epoch = this.epoch;
    const previous = this.state.status === "active" ? this.state.staff : null;
    return locked(async () => {
      if (epoch !== this.epoch || (!input && localStorage.getItem(blocked)))
        throw new Problem(401);
      const { access_token: token } = await request(
        input ? "auth/session" : "auth/refresh",
        tokens,
        { method: "POST", body: input, csrf: await context() },
      );
      let staff: Staff;
      try {
        staff = await request("admin/me", staffSchema, { token });
      } catch (err) {
        if (err instanceof Problem && err.status === 403) await revoke(token);
        throw err;
      }
      if (
        epoch !== this.epoch ||
        (previous && previous.session_id !== staff.session_id)
      )
        throw new Problem(401);
      if (input) localStorage.removeItem(blocked);
      this.token = token;
      this.change({ status: "active", staff });
      if (input) this.notify();
    });
  }
  async restore() {
    if (localStorage.getItem(blocked)) {
      this.reset(warning);
      return;
    }
    this.change({ status: "loading" });
    const epoch = this.epoch;
    try {
      await this.exchange();
    } catch (e) {
      if (epoch !== this.epoch) return;
      if (e instanceof Problem && [401, 403].includes(e.status))
        this.reset(e.status === 403 ? e.message : undefined);
      else
        this.change({
          status: "failed",
          message: "Could not restore your session.",
        });
    }
  }
  async login(input: Login) {
    this.reset();
    try {
      await this.exchange(input);
    } catch (e) {
      this.reset(
        e instanceof Problem && e.status !== 401
          ? e.message
          : "Check your email, password and authentication code.",
      );
    }
  }
  private refresh(token: string) {
    if (this.token !== token) return Promise.resolve();
    if (!this.rotating) {
      const epoch = this.epoch;
      this.rotating = this.exchange()
        .catch((e) => {
          if (this.epoch === epoch)
            this.reset("Session interrupted. Sign in again.");
          throw e;
        })
        .finally(() => {
          if (this.epoch === epoch) this.rotating = undefined;
        });
    }
    return this.rotating;
  }
  list(signal: AbortSignal) {
    return this.get("auth/sessions", sessions, signal);
  }
  async get<T>(
    path: string,
    schema: z.ZodType<T>,
    signal: AbortSignal,
    params?: Record<string, string | number | undefined>,
  ) {
    const epoch = this.epoch;
    const token = this.token;
    if (!token) throw new Problem(401);
    const read = async () => {
      const result = await request(path, schema, {
        params,
        signal,
        token: this.token,
      });
      if (epoch !== this.epoch || signal.aborted)
        throw new DOMException("Cancelled", "AbortError");
      return result;
    };
    try {
      return await read();
    } catch (e) {
      if (
        !(e instanceof Problem) ||
        e.status !== 401 ||
        epoch !== this.epoch ||
        signal.aborted
      )
        throw e;
      await this.refresh(token);
      if (epoch !== this.epoch || signal.aborted)
        throw new DOMException("Cancelled", "AbortError");
      try {
        return await read();
      } catch (err) {
        if (
          epoch === this.epoch &&
          err instanceof Problem &&
          err.status === 401
        )
          this.reset(err.message);
        throw err;
      }
    }
  }
  async post<T>(
    path: string,
    schema: z.ZodType<T>,
    body: unknown,
    params?: Record<string, string>,
  ) {
    const epoch = this.epoch;
    let token = this.token;
    if (!token) throw new Problem(401);
    try {
      return await locked(async () => {
        if (epoch !== this.epoch) throw new Problem(401);
        const csrf = await context();
        if (epoch !== this.epoch) throw new Problem(401);
        token = this.token;
        const result = await request(path, schema, {
          method: "POST",
          csrf,
          token,
          body,
          params,
        });
        if (epoch !== this.epoch) throw new Problem(401);
        return result;
      });
    } catch (e) {
      if (e instanceof Problem && e.status === 401 && epoch === this.epoch) {
        await this.refresh(token);
        // Never silently repeat an editorial write.
        throw new Problem(401, "retry_write");
      }
      throw e;
    }
  }
  async logout() {
    const epoch = this.epoch;
    try {
      // Suppress silent restoration even if the browser goes offline during revocation.
      localStorage.setItem(blocked, "1");
      await this.rotating;
      await locked(async () => {
        if (epoch !== this.epoch || !this.token) throw new Problem(401);
        try {
          await revoke(this.token);
        } catch (err) {
          if (!(err instanceof Problem) || err.status !== 401) throw err;
          const { access_token } = await request("auth/refresh", tokens, {
            method: "POST",
            csrf: await context(),
          });
          const staff = await request("admin/me", staffSchema, {
            token: access_token,
          });
          if (
            this.state.status !== "active" ||
            staff.session_id !== this.state.staff.session_id
          )
            throw new Problem(403);
          await revoke(access_token);
        }
      });
      localStorage.removeItem(blocked);
      this.reset("Signed out.");
      this.notify();
    } catch {
      this.reset(warning);
      this.notify();
    }
  }
}
