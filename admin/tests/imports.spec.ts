import { expect, test } from "@playwright/test";
import { staff } from "./signIn";
import { randomUUID } from "node:crypto";
import { readFileSync } from "node:fs";
test("bulk validation, configuration binding, CSV report and confirmed draft receipt", async ({
  page,
}) => {
  test.setTimeout(60000);
  page.setDefaultTimeout(10000);
  await staff(page, "bulk");
  await page.getByRole("link", { name: "Bulk imports" }).click();
  const file = page.getByLabel("Import file");
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  const sample = readFileSync(
    "public/import-v1/example.csv",
    "utf8",
  ).replaceAll("example-", randomUUID().slice(0, 8) + "-");
  const upload = (contents: string) =>
    file.setInputFiles({
      name: "batch.csv",
      mimeType: "text/csv",
      buffer: Buffer.from(contents),
    });
  await upload(sample + "1,invalid\n");
  await click("Validate file");
  await expect(page.getByRole("alert")).toContainText("Correct all errors");
  await expect(
    page.getByRole("button", { name: "Confirm import" }),
  ).toHaveCount(0);
  const download = page.waitForEvent("download");
  await click("Download report");
  expect((await download).suggestedFilename()).toMatch(/validation-.*csv/);
  await upload(sample);
  await click("Validate file");
  await expect(
    page.getByRole("button", { name: "Confirm import" }),
  ).toBeVisible();
  await page.getByLabel("Duplicate policy").selectOption("skip");
  await expect(
    page.getByRole("button", { name: "Confirm import" }),
  ).toHaveCount(0);
  await click("Validate file");
  await click("Confirm import");
  await click("Import drafts");
  await expect(page.getByRole("status")).toContainText("10 drafts saved");
  await page.reload();
  await expect(
    page.locator("summary").filter({ hasText: "Completed" }).first(),
  ).toBeVisible();
  const data = readFileSync("public/import-v1/example.json", "utf8").replaceAll(
    "example-",
    randomUUID().slice(0, 8) + "-",
  );
  await file.setInputFiles({
    name: "batch.json",
    mimeType: "application/json",
    buffer: Buffer.from(data),
  });
  await click("Validate file");
  await click("Confirm import");
  await click("Import drafts");
  await expect(page.getByRole("status")).toContainText("10 drafts saved");
});
