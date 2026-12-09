import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import path from "node:path";

const CSV = path.resolve(__dirname, "../../../eval/golden/hdfc/statement.csv");

async function openReport(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: "I agree" }).click();
  await page.getByLabel(/Choose statements/).setInputFiles(CSV);
  await page.getByRole("link", { name: "See your report" }).click();
  await expect(page.locator("article.card").first()).toBeVisible();
}

test("the download is disabled until an item is marked, then gives a PDF and keeps the Session", async ({ page }) => {  // E05-REQ-01, 03, 04
  await openReport(page);
  const button = page.getByRole("button", { name: "Download savings summary" });
  await expect(button).toBeDisabled();
  await expect(page.getByText("Mark an item Cancel or Dispute to get a summary.")).toBeVisible();

  const cards = page.locator("article.card");
  await cards.nth(0).getByRole("radio", { name: "Cancel" }).click();
  await expect(page.locator(".sav")).toContainText("You marked 1 to stop");
  await cards.nth(1).getByRole("radio", { name: "Dispute" }).click();
  await expect(page.locator(".sav")).toContainText("You marked 2 to stop");
  await expect(button).toBeEnabled();

  const [download] = await Promise.all([page.waitForEvent("download"), button.click()]);
  expect(download.suggestedFilename()).toBe("savings-summary.pdf");
  expect(readFileSync(await download.path()!).subarray(0, 4).toString()).toBe("%PDF");
  await expect(page.locator(".sav")).toContainText("You marked 2 to stop"); // the Session and choices are still there
});

test("a failed download says so, and an ended Session shows Session ended", async ({ page }) => {  // E05 failure paths, E04-REQ-12
  await openReport(page);
  await page.locator("article.card").first().getByRole("radio", { name: "Cancel" }).click();
  await expect(page.locator(".sav")).toBeVisible();
  let fail = true;
  await page.route("**/summary.pdf", (route) => (fail ? ((fail = false), route.abort()) : route.continue()));
  await page.getByRole("button", { name: "Download savings summary" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Could not download. Try again." })).toBeVisible();

  await page.evaluate(async () => {
    const u = performance.getEntriesByType("resource").map((e) => e.name).find((n) => n.includes("/sessions/") && n.endsWith("/recurring"))!;
    await fetch(u.replace("/recurring", ""), { method: "DELETE" });
  });
  await page.getByRole("button", { name: "Download savings summary" }).click();
  await expect(page.getByRole("heading", { name: "Your session ended." })).toBeVisible();
});
