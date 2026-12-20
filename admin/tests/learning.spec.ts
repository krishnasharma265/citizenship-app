import { expect, test } from "@playwright/test";
import { staff } from "./signIn";
import { randomUUID } from "node:crypto";

test("bilingual authoring through independent review and withdrawal", async ({
  page,
  browser,
}) => {
  test.setTimeout(90000);
  const review = await browser.newPage({
    baseURL: "http://localhost:5173",
    viewport: { width: 390, height: 844 },
  });
  review.setDefaultTimeout(9000);
  const post = await staff(page, "author");
  const approve = await staff(review, "independent");
  const prefix = "synthetic8d-" + randomUUID().slice(0, 8) + "-";
  const today = new Date().toISOString().slice(0, 10);
  const due = new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10);
  const source = {
    kind: "source",
    classification: "administrative",
    evidence: {
      verification_record: "test",
      attribution: "test",
      restrictions: "isolated",
    },
    key: prefix + "source",
    revision: 1,
    verified_on: today,
    review_due: due,
    reuse: "link_only",
    rights_record: "synthetic8d-test-only",
    url: "https://www.canada.ca/",
    locator: "Test link",
    title: { en: "Test link", fr: "Lien de test" },
    authority: { en: "Government of Canada", fr: "Gouvernement du Canada" },
  };
  const result = await post("import", { schema_version: 1, items: [source] });
  const id = result.items[0].id;
  await post(id + "/actions", { action: "submit", version: 1, reason: "test" });
  await approve(id + "/actions", {
    action: "approve",
    bilingual: true,
    version: 2,
    reason: "test",
  });
  await approve(id + "/actions", {
    action: "publish",
    version: 3,
    reason: "test",
  });
  await page.getByRole("link", { name: "Learning content" }).click();
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  async function choose(kind: string) {
    await button("Choose " + kind).click();
    await page.getByLabel("Find " + kind).fill(prefix + kind);
    await page
      .locator(".options>button")
      .filter({ hasText: prefix + kind })
      .first()
      .click();
  }
  async function create(kind: string) {
    await button(kind[0].toUpperCase() + kind.slice(1) + "s").click();
    await button("New " + kind).click();
    await page.getByLabel("Stable key").fill(prefix + kind);
    await page.getByLabel("Position").fill("7");
    await page.getByLabel("English title").fill("Test " + kind);
    await page.getByLabel("French title").fill("Fiche " + kind);
    await page.getByLabel("Review due").fill(due);
    if (kind === "topic") await choose("chapter");
    if (kind === "concept" || kind === "lesson") await choose("topic");
    if (kind === "lesson") await choose("concept");
    if (kind === "concept") {
      await page.getByLabel("English description").fill("Test description");
      await page.getByLabel("French description").fill("Description de test");
    }
    await choose("source");
  }
  async function save() {
    await button("Validate draft").click();
    await expect(
      page.getByText(/Draft structure and references/),
    ).toBeVisible();
    await button("Save draft").click();
    await expect(
      page.getByRole("heading", { name: "Revision history" }),
    ).toBeVisible();
  }
  async function submit() {
    const path = page.waitForResponse((r) => r.url().endsWith("/actions"));
    await button("Submit for review").click();
    await page
      .getByRole("dialog")
      .getByText("Submit for review", { exact: true })
      .click();
    const r = await path;
    expect(r.status()).toBe(200);
    await expect(
      page.getByText(/Submitted for independent review/),
    ).toBeVisible();
    return r.url().split("/").at(-2);
  }
  await create("chapter");
  await page.getByLabel("Reuse").selectOption("original");
  await page.getByLabel("Rights record").fill("synthetic8d-test-only");
  await page.getByLabel("Verified on").fill(today);
  await save();
  const chapter = await submit();
  expect(chapter).toBeTruthy();
  await review.goto("/review");
  await review.getByLabel("Search revisions").fill(prefix + "chapter");
  await review.getByRole("button", { name: prefix + "chapter · r1" }).click();
  await expect(review.getByText("Revision comparison")).toBeVisible();
  await review.locator("summary").first().click();
  await expect(
    review.getByText("Test link", { exact: true }).first(),
  ).toBeVisible();
  async function decide(title: string, note: string) {
    await review.getByLabel("Decision note").fill(note);
    await review.getByRole("button", { name: title, exact: true }).click();
    await review
      .getByRole("dialog")
      .getByRole("button", { name: title, exact: true })
      .click();
  }
  await decide("Add comment", "Check both titles");
  await expect(
    review.locator("p").filter({ hasText: "Check both titles" }),
  ).toBeVisible();
  await review.getByLabel("Decision note").fill("Test approval");
  await expect(
    review.getByRole("button", { name: "Approve revision" }),
  ).toBeDisabled();
  await review.getByRole("checkbox").check();
  await decide("Approve revision", "Test approval");
  await expect(review.getByText("Approved", { exact: true })).toBeVisible();
  await review.getByRole("button", { name: "Back to queue" }).click();
  await review.getByRole("button", { name: "Approved", exact: true }).click();
  await review.getByRole("button", { name: prefix + "chapter · r1" }).click();
  await decide("Publish revision", "Synthetic test only");
  await expect(review.getByText("Published", { exact: true })).toBeVisible();
  await page.reload();
  await page.getByLabel("Search titles or key").fill(prefix);
  await page.getByLabel("Revision status").selectOption("published");
  await page
    .getByRole("button", { name: "Open " + prefix + "chapter · r1" })
    .click();
  await button("New revision").click();
  await page.getByLabel("English title").fill("Replacement chapter");
  await save();
  await expect(page.locator(".history")).toHaveCount(2);
  await expect(page.locator(".history").last()).toContainText("Published");
  await button("Back to chapters").click();
  for (const kind of ["topic", "concept"]) {
    await create(kind);
    await save();
    await button("Back to " + kind + "s").click();
  }
  await create("lesson");
  await page.getByLabel("English body").fill("<script>alert(1)</script>");
  await page.getByLabel("French body").fill("Contenu français");
  await button("Preview").click();
  await expect(page.locator(".preview script")).toHaveCount(0);
  await button("Validate draft").click();
  await expect(page.getByRole("alert")).toContainText("plain text");
  await page.getByLabel("English body").fill("Original text");
  await page.context().setOffline(true);
  await button("Save draft").click();
  await expect(page.getByRole("alert")).toContainText("Connection lost");
  await page.context().setOffline(false);
  // A replay would cause the next dry run to report an unchanged revision.

  await save();
  await button("Edit draft").click();
  await page.getByLabel("French body").fill("Contenu révisé");
  await save();
  await submit();
  await review.getByLabel("Open navigation").click();
  await review.getByRole("link", { name: "Learning content" }).click();
  await expect(review.getByRole("button", { name: "New chapter" })).toHaveCount(
    0,
  );
  await review.getByLabel("Search titles or key").fill(prefix);
  await review
    .getByRole("button", { name: "Open " + prefix + "chapter · r1" })
    .click();
  await review.getByLabel("Withdrawal reason").fill("Test archive");
  await review.getByRole("button", { name: "Withdraw revision" }).click();
  await review
    .getByRole("dialog")
    .getByRole("button", { name: "Withdraw revision" })
    .click();
  await expect(review.getByText(/Revision withdrawn/)).toBeVisible();
  expect(
    await review.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await review.close();
});
