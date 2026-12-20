import { expect, test } from "@playwright/test";
import { signIn } from "./signIn";
test("real staff MFA, HTTP-only restoration, table, denied route and logout", async ({
  page,
}) => {
  await signIn(page, "editor");
  await expect(
    page.getByRole("heading", { name: "Workspace overview" }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: /Learning content/ }),
  ).toBeVisible();
  await expect(page.getByRole("link", { name: /Audit/ })).toHaveCount(0);
  await expect(page.getByRole("table")).toContainText("Current");
  expect(
    await page.evaluate(() => [
      document.cookie,
      Object.keys(localStorage),
      Object.keys(sessionStorage),
    ]),
  ).toEqual(["", [], []]);
  await page.getByLabel("Search sessions").fill("nomatch");
  await expect(page.getByText("No matching sessions.")).toBeVisible();
  await page.getByLabel("Dark theme").click();
  await page.reload();
  await expect(page.getByLabel("Light theme")).toBeVisible();
  await page.goto("/audit");
  await expect(
    page.getByRole("heading", { name: "Access denied" }),
  ).toBeVisible();
  await page.getByLabel("Account menu").click();
  await page.getByRole("button", { name: "Sign out" }).click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Sign out" })
    .click();
  await expect(page.getByText("Signed out.")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Email address")).toBeVisible();
});
test("learner denied and cookie revoked", async ({ page }) => {
  await signIn(page, "learner");
  await expect(page.getByRole("alert")).toContainText("Access denied");
  await expect(page.getByRole("navigation")).toHaveCount(0);
  expect(
    (await page.context().cookies()).some((c) => c.name.endsWith("cp_refresh")),
  ).toBe(false);
});
test("narrow reviewer navigation and keyboard dismissal", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await signIn(page, "reviewer");
  await expect(page.getByRole("table")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.getByLabel("Open navigation").click();
  await expect(page.getByLabel("Close navigation")).toBeFocused();
  await expect(page.getByRole("link", { name: /Review/ })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("navigation")).toBeHidden();
  await expect(page.getByLabel("Open navigation")).toBeFocused();
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.getByLabel("Dark theme").click();
  await expect(page.locator(".shell")).toHaveClass(/dark/);
  await page.getByLabel("Light theme").click();
  await expect(page.locator(".shell")).not.toHaveClass(/dark/);
});
test("restore failure stays closed and supports retry", async ({ page }) => {
  await page.route("**/auth/context", (route) => route.abort());
  await page.goto("/review");
  await expect(page.getByRole("alert")).toContainText("Could not restore");
  await page.unroute("**/auth/context");
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(
    page.getByRole("heading", { name: "Staff sign in" }),
  ).toBeVisible();
});
test("auditor logout during network failure blocks silent recovery", async ({
  page,
}) => {
  await signIn(page, "auditor");
  await expect(page.getByRole("table")).toBeVisible();
  await page.goto("/editorial");
  await expect(
    page.getByRole("heading", { name: "Access denied" }),
  ).toBeVisible();
  await expect(page.getByRole("link", { name: /Audit/ })).toBeVisible();
  await page.route("**/auth/session", (route) => route.abort());
  await page.getByLabel("Account menu").click();
  await page.getByRole("button", { name: "Sign out" }).click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Sign out" })
    .click();
  await expect(page.getByRole("alert")).toContainText("could not be confirmed");
  await page.reload();
  await expect(page.getByRole("alert")).toContainText("could not be confirmed");
  await expect(page.getByRole("table")).toHaveCount(0);
});
