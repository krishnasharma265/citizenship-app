import { expect, test, type Page } from "@playwright/test";
import { staff } from "./signIn";

async function download(page: Page) {
  await page.getByLabel("Export purpose").selectOption("access_review");
  await page.getByRole("button", { name: "Export CSV" }).click();
  const file = page.waitForEvent("download");
  await page.getByRole("dialog").getByText("Download CSV").click();
  expect(await (await file).failure()).toBeNull();
}
test("administrator manages a disposable learner and exports aggregate metrics", async ({
  page,
}) => {
  await staff(page, "administrator");
  await page.getByRole("link", { name: "Users", exact: true }).click();
  await page
    .getByRole("combobox", { name: "Role", exact: true })
    .selectOption("learner");
  await page
    .locator("tbody tr")
    .filter({ hasText: "Learner" })
    .first()
    .locator(".title-link")
    .click();
  for (const action of ["Suspend account", "Reactivate account"]) {
    await page.getByLabel("Documented reason").selectOption("access_review");
    await page.getByRole("button", { name: action }).click();
    await page
      .getByRole("dialog")
      .getByRole("button", { name: "Confirm change" })
      .click();
    await expect(
      page.getByRole("button", {
        name:
          action === "Suspend account"
            ? "Reactivate account"
            : "Suspend account",
      }),
    ).toBeVisible();
  }
  await page.getByRole("link", { name: "Analytics", exact: true }).click();
  await page.getByLabel("Reporting window").selectOption("7");
  await expect(page.getByText(/As of .*7 UTC days/)).toBeVisible();
  await download(page);
});
test("auditor inspects correlated import events and exports", async ({
  page,
}) => {
  await staff(page, "logs");
  await page.getByRole("link", { name: "Audit", exact: true }).click();
  const item = page.locator(".event").first();
  await item.locator("summary").click();
  const id = await item
    .locator("dt")
    .filter({ hasText: "Request id" })
    .locator("+ dd")
    .innerText();
  await page.getByLabel("Request id").fill(id);
  await page.getByText("Apply filters").click();
  await expect(page.locator(".event")).toHaveCount(1);
  await download(page);
});
