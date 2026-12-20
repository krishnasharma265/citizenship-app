import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
import { staff } from "./signIn";
test("source authoring, verification gaps, revision history and bilingual guidance", async ({
  page,
}) => {
  test.setTimeout(65000);
  page.setDefaultTimeout(10000);
  await staff(page, "legal");
  const prefix = "synthetic8d-" + randomUUID().slice(0, 8) + "-";
  const click = async (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  const fill = async (name: string, text: string) =>
    page.getByRole("textbox", { name, exact: true }).fill(text);
  const due = new Date(Date.now() + 86400000 * 7).toISOString().slice(0, 10);
  const url = "https://www.canada.ca/";
  async function bilingual(field: string) {
    await fill("English " + field, "Test " + field);
    await fill("French " + field, "Essai " + field);
  }
  async function save() {
    await click("Validate draft");
    await expect(
      page.getByText(/Draft structure and references validated/),
    ).toBeVisible();
    await click("Save draft");
    await expect(
      page.getByRole("heading", { name: "Revision comparison" }),
    ).toBeVisible();
  }
  await page.getByRole("link", { name: "Legal and sources" }).click();
  await click("New source");
  await fill("Stable key", prefix + "source");
  await page.getByLabel("Source classification").selectOption("administrative");
  await bilingual("title");
  await bilingual("authority");
  await fill("Document locator", "Synthetic locator");
  await fill("Official URL", "javascript:alert(1)");
  await page.getByLabel("Review due").fill(due);
  await click("Validate draft");
  await expect(page.getByRole("alert")).toContainText("HTTPS");
  await fill("Official URL", url);
  await fill("English title", "<script>test</script>");
  await click("Preview");
  await expect(page.locator(".preview script")).toHaveCount(0);
  await expect(page.locator(".preview")).toContainText("<script>test</script>");
  await fill("English title", "Test title");
  await page.getByLabel("Reuse").selectOption("link_only");
  await fill("Usage restrictions", "Test environment only");
  await save();
  await expect(
    page.getByText("Provide a supporting verification record."),
  ).toBeVisible();
  await click("Edit draft");
  await page.getByLabel("Review due").fill(due);
  await fill("Document locator", "Second locator");
  await save();
  await expect(
    page.getByText("Synthetic locator", { exact: true }),
  ).toBeVisible();
  await click("Submit for review");
  await click("Submit");
  await expect(page.getByText("In review", { exact: true })).toBeVisible();
  await click("Revision history");
  await expect(page.getByRole("table")).toContainText(prefix + "source · r2");
  for (const kind of ["rule", "guide"]) {
    await click(
      kind === "rule" ? "Citizenship requirements" : "Guidance and roadmaps",
    );
    await click("New " + kind);
    await fill("Stable key", prefix + kind);
    if (kind === "rule") {
      await bilingual("statement");
      await fill("Legislative reference", "Synthetic citation");
    } else {
      await bilingual("title");
      await bilingual("disclaimer");
      await bilingual("instruction");
      await bilingual("checklist item 1");
      await fill("Official handoff URL", url);
      await page.getByLabel("Guidance category").selectOption("documents");
    }
    await click("Choose source");
    await page.getByLabel("Find source").fill(prefix + "source");
    await page
      .locator(".options>button")
      .filter({ hasText: prefix + "source" })
      .first()
      .click();
    await page.getByLabel("Review due").fill(due);
    await save();
    await expect(
      page.getByText(/A pinned dependency is unavailable/),
    ).toBeVisible();
    await click("Back to queue");
  }
});
