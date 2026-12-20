import { z } from "zod";
import { beforeEach, expect, it, vi } from "vitest";
import { Session } from "./session";
import { api } from "../../core/api";
import { AxiosError, type AxiosResponse } from "axios";
const staff = {
  user_id: crypto.randomUUID(),
  session_id: crypto.randomUUID(),
  role: "editor",
  permissions: ["content:write", "sessions:manage"],
};
let refresh = 0,
  fail = false,
  other = false;
beforeEach(() => {
  refresh = 0;
  fail = false;
  other = false;
  vi.stubGlobal("localStorage", { getItem: () => null });
  vi.stubGlobal("navigator", {
    locks: { request: (_: string, fn: () => Promise<void>) => fn() },
  });
  api.defaults.adapter = async (config) => {
    let data: unknown;
    switch (config.url) {
      case "auth/context":
        data = { csrf_token: "signed" };
        break;
      case "auth/refresh":
        expect(config.headers["X-CSRF-Token"]).toBe("signed");
        refresh++;
        data = { access_token: "token" + refresh };
        break;
      case "admin/me":
        data = other
          ? {
              ...staff,
              session_id: crypto.randomUUID(),
              user_id: crypto.randomUUID(),
            }
          : staff;
        break;
      case "auth/sessions":
        if (fail || config.headers.Authorization === "Bearer token1")
          throw new AxiosError("hidden", undefined, config, undefined, {
            status: 401,
          } as AxiosResponse);
        data = [];
        break;
      default:
        throw Error("Unexpected request");
    }
    return { data, status: 200, statusText: "OK", headers: {}, config };
  };
});
const make = () => new Session(vi.fn(), vi.fn());
it("restores, coalesces concurrent 401s and retries GET once", async () => {
  const session = make();
  await session.restore();
  expect(session.snapshot()).toEqual({ status: "active", staff });
  const signal = new AbortController().signal;
  expect(
    await Promise.all([session.list(signal), session.list(signal)]),
  ).toEqual([[], []]);
  expect(refresh).toBe(2);
});
it("closes the session on a second unauthorized response", async () => {
  const session = make();
  await session.restore();
  fail = true;
  await expect(
    session.list(new AbortController().signal),
  ).rejects.toMatchObject({ status: 401 });
  expect(session.snapshot().status).toBe("guest");
  expect(refresh).toBe(2);
});
it("refuses to replay reads under a different account", async () => {
  const session = make();
  await session.restore();
  other = true;
  await expect(
    session.list(new AbortController().signal),
  ).rejects.toMatchObject({ status: 401 });
  expect(session.snapshot().status).toBe("guest");
});
it("does not rotate on cancellation", async () => {
  const session = make();
  await session.restore();
  await expect(session.list(AbortSignal.abort())).rejects.toMatchObject({
    name: "AbortError",
  });
  expect(refresh).toBe(1);
});

it("signs editorial writes and never silently replays an unauthorized mutation", async () => {
  const session = make();
  await session.restore();
  const adapter = api.defaults.adapter;
  if (typeof adapter !== "function")
    throw new Error("Expected the test adapter");
  let writes = 0;
  api.defaults.adapter = async (config) => {
    if (config.url !== "admin/content/import") return adapter(config);
    writes++;
    expect(config.headers.Authorization).toBe("Bearer token1");
    expect(config.headers["X-CSRF-Token"]).toBe("signed");
    throw new AxiosError("private", undefined, config, undefined, {
      status: 401,
    } as AxiosResponse);
  };
  await expect(
    session.post("admin/content/import", z.unknown(), {}),
  ).rejects.toMatchObject({ code: "retry_write" });
  expect(refresh).toBe(2);
  expect(writes).toBe(1);
});
