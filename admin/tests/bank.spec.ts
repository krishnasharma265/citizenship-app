import { expect, test } from "@playwright/test";
import { randomUUID } from "node:crypto";
import { staff } from "./signIn";

test("question inventories, option editing and a review-only specification", async ({
  page,
  browser,
}) => {
  test.setTimeout(90000);
  const reviewer = await browser.newPage({ baseURL: "http://localhost:5173" });
  const post = await staff(page, "bank");
  const approve = await staff(reviewer, "bank-reviewer");
  const prefix = "synthetic8d-" + randomUUID().slice(0, 8) + "-";
  const today = new Date().toISOString().slice(0, 10);
  const due = new Date(Date.now() + 86400000 * 15).toISOString().slice(0, 10);
  const pin = (key: string) => ({ key: prefix + key, revision: 1 });
  const sources = [pin("source")];
  const common = {
    verified_on: today,
    review_due: due,
    rights_record: "synthetic8d-test-only",
    reuse: "original",
  };
  const rows = [
    {
      kind: "source",
      classification: "administrative",
      evidence: {
        verification_record: "test",
        attribution: "test",
        restrictions: "isolated",
      },
      ...pin("source"),
      ...common,
      reuse: "link_only",
      url: "https://www.canada.ca/",
      locator: "Test only",
      title: { en: "Test link", fr: "Lien test" },
      authority: { en: "Canada", fr: "Canada" },
    },
    {
      kind: "chapter",
      ...pin("chapter"),
      ...common,
      sources,
      title: { en: "Test region", fr: "Région test" },
    },
    {
      kind: "topic",
      ...pin("topic"),
      ...common,
      sources,
      chapter: pin("chapter"),
      title: { en: "Test pairs", fr: "Paires test" },
    },
    {
      kind: "concept",
      ...pin("concept"),
      ...common,
      sources,
      topic: pin("topic"),
      title: { en: "Test map", fr: "Carte test" },
    },
  ];
  const decided = async (id: string) => {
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
  };
  for (const item of rows) {
    const { items } = await post("import", {
      schema_version: 1,
      items: [item],
    });
    const { id } = items[0];
    await post(id + "/actions", {
      action: "submit",
      version: 1,
      reason: "test",
    });
    await decided(id);
  }
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  async function choose(kind: string) {
    await click("Choose " + kind);
    await page.getByLabel("Find " + kind).fill(prefix + kind);
    await page
      .locator(".options>button")
      .filter({ hasText: prefix + kind })
      .click();
  }
  async function save() {
    await click("Validate draft");
    await expect(page.getByText(/Draft validated/)).toBeVisible();
    await click("Save draft");
  }
  async function submit() {
    const result = page.waitForResponse((r) => r.url().endsWith("/actions"));
    await click("Submit for review");
    await page
      .getByRole("dialog")
      .getByRole("button", { name: "Submit for review" })
      .click();
    const r = await result;
    expect(r.status()).toBe(200);
    await expect(
      page.getByText(/Submitted for independent review/),
    ).toBeVisible();
    return r.url().split("/").at(-2)!;
  }
  await page.getByRole("link", { name: "Question bank" }).click();
  for (const pool of ["practice", "mock"]) {
    if (pool === "mock") await click("Mock examination");
    await click("New " + pool + " question");
    await page.getByLabel("Question key").fill(prefix + pool);
    await page.getByLabel("English prompt").fill("Test " + pool + "?");
    await page.getByLabel("French prompt").fill("Essai " + pool + " ?");
    await page.getByLabel("English explanation").fill("Test explanation");
    await page.getByLabel("French explanation").fill("Explication de test");
    if (pool === "practice") {
      await click("Add option");
      await click("Remove option 3");
      for (const n of [1, 2]) {
        await page.getByLabel("English option " + n).fill("Option " + n);
        await page.getByLabel("French option " + n).fill("Choix " + n);
      }
    } else await click("True false");
    await page.getByLabel("Correct answer 2").check();
    await choose("concept");
    await choose("source");
    await page.getByLabel("Review due").fill(due);
    await page.getByLabel("Verified on").fill(today);
    await page.getByLabel("Reuse").selectOption("original");
    await page.getByLabel("Rights record").fill("synthetic8d-test-only");
    await click("Preview");
    await expect(page.locator(".preview")).toContainText(prefix + "chapter");
    await save();
    await expect(
      page.getByRole("heading", { name: "Revision history" }),
    ).toBeVisible();
    if (pool === "practice") {
      await click("Edit draft");
      await page.getByLabel("English prompt").fill("<script>test</script>");
      await click("Preview");
      await expect(page.locator("article script")).toHaveCount(0);
      await click("Validate draft");
      await expect(page.getByRole("alert")).toContainText("plain text");
      await page.getByLabel("English prompt").fill("New test?");
      await save();
      await expect(page.locator(".history")).toHaveCount(2);
    } else {
      await decided(await submit());
    }
    await click("Back to questions");
  }
  await page.reload();
  await click("Mock examination");
  await page.getByLabel("Chapter key").fill(prefix + "chapter");
  await expect(page.getByRole("table")).toContainText("Test mock?");
  await expect(page.getByRole("table")).not.toContainText("Explication");
  await page.getByRole("link", { name: "Examinations" }).click();
  await expect(page.getByText("Active baseline · r1")).toBeVisible();
  await click("New from baseline");
  await page.getByLabel("Question count").fill("100000");
  await page.getByLabel("Review due").fill(due);
  await choose("source");
  await save();
  await expect(
    page.getByRole("button", { name: "Submit for review" }),
  ).toBeDisabled();
  await click("New revision");
  await page.getByLabel("Question count").fill("1");
  await page.getByLabel("Passing threshold").fill("1");
  await page.getByLabel("Multiple choice").uncheck();
  await save();
  await expect(
    page.getByRole("button", { name: "Submit for review" }),
  ).toBeEnabled();
  await submit();
  await expect(page.getByText("Active baseline · r1")).toBeVisible();
  await expect(
    page.getByText("In review", { exact: true }).first(),
  ).toBeVisible();
  await reviewer.close();
});
