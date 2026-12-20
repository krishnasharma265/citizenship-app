import { expect, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { join, resolve } from "node:path";

export async function signIn(page: Page, role: string) {
  const file = join(process.env.CP_TEST_DIR!, role + ".json");
  const { email, password } = JSON.parse(readFileSync(file, "utf8"));
  await page.goto("/");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password").fill(password);
  // The server rejects reused time steps. Avoid crossing a step during submission.
  const code = execFileSync(
    resolve("../backend/.venv/bin/python"),
    [
      "-c",
      `import pyotp,sys,json,time
seed=json.load(open(sys.argv[1]))['seed']
if time.time()%30>26: time.sleep(4)
print(pyotp.TOTP(seed).now() if seed else '000000')`,
      file,
    ],
    { encoding: "utf8" },
  ).trim();
  await page.getByLabel("Authenticator code").fill(code);
  await page.getByRole("button", { name: "Sign in" }).click();
}

// Only use disposable staff accounts. The reserved namespace is rejected outside testing.
export async function staff(page: Page, file: string) {
  const login = page.waitForResponse(
    (r) => r.url().endsWith("/auth/session") && r.status() === 200,
  );
  await signIn(page, file);
  const token = (await (await login).json()).access_token;
  await expect(page.getByRole("table")).toBeVisible();
  return async (path: string, body: unknown) => {
    const context = await page.request.get("/api/v1/auth/context");
    const r = await page.request.post("/api/v1/admin/content/" + path, {
      headers: {
        Origin: "http://localhost:5173",
        "X-CSRF-Token": (await context.json()).csrf_token,
        Authorization: "Bearer " + token,
      },
      data: body,
    });
    expect(r.status()).toBe(200);
    return r.json();
  };
}
