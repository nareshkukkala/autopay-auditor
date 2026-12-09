import { expect, test, type Page } from "@playwright/test";
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";

const API = `http://localhost:${process.env.E2E_API_PORT ?? "8765"}`;
const CSV = path.resolve(__dirname, "../../../eval/golden/hdfc/statement.csv");
const digits = (s: string) => s.replace(/[^0-9.]/g, "");

/** Consent, upload the synthetic statement and open the report. The API has no Claude key here, so every item takes the raw-narration fallback and asks "Is this yours?". */
async function openReport(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: "I agree" }).click();
  await page.getByLabel(/Choose statements/).setInputFiles(CSV);
  await page.getByRole("link", { name: "See your report" }).click();
  await expect(page.getByRole("heading", { name: "Your recurring payments" })).toBeVisible();
  await expect(page.locator("article.card").first()).toBeVisible();
}

test("report shows the API totals and every item with its raw narration", async ({ page }) => {  // E04-REQ-01, 10
  const body = page.waitForResponse((r) => r.url().endsWith("/recurring") && r.ok());
  await openReport(page);
  const api = await (await body).json();
  expect(digits(await page.locator(".total").innerText())).toBe(digits(api.total_yearly_cost));
  await expect(page.locator("article.card")).toHaveCount(api.items.length);
  for (const i of api.items) await expect(page.getByText(`Bank wrote: ${i.raw_narration}`).first()).toBeVisible();
  await expect(page.getByText("Nothing is saved after this session.")).toContainText("lost if you reload"); // E04-REQ-18
});

test("marking two items Cancel shows the API savings and a failed save reverts", async ({ page }) => {  // E04-REQ-02, 10
  await openReport(page);
  const cards = page.locator("article.card");
  expect(await page.locator(".sav").count()).toBe(0); // no action starts selected
  await expect(page.getByRole("radio", { checked: true })).toHaveCount(0);

  let fail = true; // first save fails once
  await page.route("**/action", (route) => (fail ? ((fail = false), route.abort()) : route.continue()));
  await cards.nth(0).getByRole("radio", { name: "Cancel" }).click();
  await expect(cards.nth(0).getByRole("alert")).toHaveText("Could not save. Try again.");
  await expect(cards.nth(0).getByRole("radio", { checked: true })).toHaveCount(0);

  await cards.nth(0).getByRole("radio", { name: "Cancel" }).click();
  await expect(page.locator(".sav")).toContainText("You marked 1 to stop"); // the first save has landed
  const second = page.waitForResponse((r) => r.url().endsWith("/action") && r.ok());
  await cards.nth(1).getByRole("radio", { name: "Cancel" }).click();
  const api = await (await second).json();
  await expect(page.locator(".sav")).toContainText("You marked 2 to stop");
  expect(digits(await page.locator(".sav strong").innerText())).toBe(digits(api.savings_yearly));

  await cards.nth(1).getByRole("radio", { name: "Cancel" }).click(); // tapping again clears it
  await expect(page.locator(".sav")).toContainText("You marked 1 to stop");
});

test("Is this yours: No selects Dispute, Yes clears the prompt, Not sure keeps a hint", async ({ page }) => {  // E04-REQ-05, INV-10
  await openReport(page);
  const prompts = page.getByLabel("Is this yours?");
  const before = await prompts.count();
  expect(before).toBeGreaterThan(2);
  await prompts.nth(0).getByRole("button", { name: "No, I don't know it" }).click();
  await expect(page.getByRole("radio", { name: "Dispute", checked: true })).toHaveCount(1);
  await prompts.nth(0).getByRole("button", { name: "Yes, it's mine" }).click();
  await expect(prompts).toHaveCount(before - 2);
  await prompts.nth(0).getByRole("button", { name: "Not sure" }).click();
  await expect(page.getByText("Still not sure?")).toBeVisible();
});

test("Review jumps to a marked card even under the Needs a look filter", async ({ page }) => {  // savings bar
  await openReport(page);
  const first = page.locator("article.card").first();
  const name = (await first.locator("strong").first().innerText()).trim().replace(/^Possibly /, "");
  await first.getByRole("radio", { name: "Cancel" }).click();
  await expect(page.locator(".sav")).toBeVisible();
  await page.getByRole("button", { name: "Needs a look" }).click();
  await expect(page.locator("article.card", { hasText: name })).toHaveCount(0); // decided items leave that list
  await page.getByRole("button", { name: "Review" }).click();
  await expect(page.locator("article.card", { hasText: name })).toBeFocused();
  await expect(page.getByRole("button", { name: "All" })).toHaveAttribute("aria-pressed", "true");
});

test("the unused checkbox follows the user's own mark, not the code's flag", async ({ page }) => {  // E04-REQ-08
  await openReport(page);
  await page.locator("article.card", { hasText: "IRONPEAK GYM" }).getByRole("link", { name: "See details" }).click();
  const box = page.getByLabel("I don't use this");
  await expect(box).not.toBeChecked(); // the code already flagged the gym as maybe unused
  await box.click();
  await expect(box).toBeChecked();
  await box.click();
  await expect(box).not.toBeChecked();
});

test("coming back for another statement keeps the Session and the report link", async ({ page }) => {  // E04-REQ-06
  await openReport(page);
  await page.getByRole("button", { name: "It's on another account or bank" }).click();
  await page.getByRole("link", { name: "Upload another statement" }).click();
  await expect(page.getByLabel(/Choose statements/)).toBeVisible();
  await expect(page.getByRole("link", { name: "See your report" })).toBeVisible();
});

test("the action control is a native radio group with no choice preselected", async ({ page }) => {  // accessibility floor
  await openReport(page);
  const group = page.getByRole("radiogroup").first();
  await expect(group.getByRole("radio")).toHaveCount(3);
  await group.getByRole("radio").first().focus();
  await page.keyboard.press("ArrowRight");
  await expect(group.getByRole("radio", { name: "Cancel" })).toBeChecked();
});

test("Anything missing shows on the report and each chip answers", async ({ page }) => {  // E04-REQ-06
  await openReport(page);
  await expect(page.getByRole("heading", { name: "Anything missing?" })).toBeVisible();
  await page.getByRole("button", { name: "It's on another account or bank" }).click();
  await expect(page.getByText("Add that account's statement")).toBeVisible();
  await expect(page.getByRole("link", { name: "Upload another statement" })).toBeVisible();
  await page.getByRole("button", { name: "Nothing is missing" }).click();
  await expect(page.getByText("Your list is complete as far as we can see.")).toBeVisible();
});

test("Item detail shows the explanation and history, and Back keeps the list", async ({ page }) => {  // E04-REQ-19
  await openReport(page);
  const name = (await page.locator("article.card strong").first().innerText()).trim();
  await page.locator("article.card").first().getByRole("link", { name: "See details" }).click();
  await expect(page.getByRole("heading", { name })).toBeVisible();
  await expect(page.getByText(/Bank wrote:/)).toBeVisible();
  await expect(page.getByRole("heading", { name: "Debit history" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "What this is" })).toBeVisible();
  await page.getByRole("link", { name: "← Back to list" }).click();
  await expect(page.locator("article.card").first()).toBeFocused();
});

test("an ended session shows the Session ended screen and keeps no choices", async ({ page }) => {  // E04-REQ-12, INV-8
  await openReport(page);
  await page.evaluate(async (api) => {
    const w = performance.getEntriesByType("resource").map((e) => e.name).find((n) => n.includes("/sessions/") && n.endsWith("/recurring"))!;
    await fetch(w.replace("/recurring", ""), { method: "DELETE" });
  }, API);
  await page.locator("article.card").first().getByRole("radio", { name: "Cancel" }).click();
  await expect(page.getByRole("heading", { name: "Your session ended." })).toBeVisible();
  await page.getByRole("link", { name: "Start again" }).click();
  await expect(page.getByRole("button", { name: "I agree" })).toBeVisible();
});

test("a reload loses the report and says why", async ({ page }) => {  // E04-REQ-12, E04-REQ-18
  await openReport(page);
  await page.reload();
  await expect(page.getByRole("heading", { name: "Your session ended." })).toBeVisible();
});

test("no browser code adds or rounds money", () => {  // E04-REQ-10, AD-11
  const root = path.resolve(__dirname, "..");
  const files = ["app", "components", "lib"].flatMap((d) => (readdirSync(path.join(root, d), { recursive: true }) as string[]).filter((f) => /\.tsx?$/.test(f)).map((f) => path.join(root, d, f)));
  for (const f of files) expect(readFileSync(f, "utf8"), f).not.toMatch(/parseFloat|toFixed|\.reduce\(|Math\.round/);
});

test("the report logs a count-only view event", async ({ page }) => {  // E04-REQ-11, 10
  const events: string[] = [];
  page.on("request", (r) => r.url().endsWith("/events") && events.push(r.postData() ?? ""));
  await openReport(page);
  await expect.poll(() => events).toContain('{"event":"report_viewed"}');
});
