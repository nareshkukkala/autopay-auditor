import { expect, test, type Page } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import path from "node:path";

const CSV = path.resolve(__dirname, "../../../eval/golden/hdfc/statement.csv");
const GUIDANCE = path.resolve(__dirname, "../content/guidance.json");

type Flag = { type: string; detail: string };
type Item = { id: string; merchant: string; raw_narration: string; channel: string; flags: Flag[]; amounts: { date: string; amount: string }[] };

/** Upload, open the report and return what the API sent so tests can pick items by channel and flag. */
async function report(page: Page): Promise<Item[]> {
  const body = page.waitForResponse((r) => r.url().endsWith("/recurring") && r.ok());
  await page.goto("/");
  await page.getByRole("button", { name: "I agree" }).click();
  await page.getByLabel(/Choose statements/).setInputFiles(CSV);
  await page.getByRole("link", { name: "See your report" }).click();
  return (await (await body).json()).items;
}

async function open(page: Page, item: Item, action: "Cancel" | "Dispute") {
  const card = page.locator(`#card-${item.id}`);
  await card.getByRole("radio", { name: action }).click();
  await expect(card.getByRole("radio", { name: action })).toBeChecked();
  await card.getByRole("link", { name: "See details" }).click();
}

const words = (s: string) => s.trim().split(/\s+/).length;

test("each channel's guide has at most 6 steps of 20 words or fewer, in the content file", () => {  // E04-REQ-03
  const g = JSON.parse(readFileSync(GUIDANCE, "utf8"));
  for (const [ch, c] of Object.entries<{ generic: string[]; apps?: Record<string, string[]> }>(g.cancel)) {
    for (const steps of [c.generic, ...Object.values(c.apps ?? {})]) {
      expect(steps.length, ch).toBeLessThanOrEqual(6);
      for (const s of steps) expect(words(s), s).toBeLessThanOrEqual(20);
    }
  }
});

test("Cancel shows each channel's steps; UPI has an app picker; feedback sends only allowed fields", async ({ page }) => {  // E04-REQ-03, 11
  const items = await report(page);
  const events: string[] = [];
  page.on("request", (r) => r.url().endsWith("/events") && events.push(r.postData() ?? ""));
  const g = JSON.parse(readFileSync(GUIDANCE, "utf8"));

  const upi = items.find((i) => i.channel === "upi_autopay")!;
  await open(page, upi, "Cancel");
  await expect(page.getByText(g.cancel.upi_autopay.where)).toBeVisible();
  await expect(page.getByRole("button", { name: "PhonePe" })).toBeVisible();
  await expect(page.getByText(g.cancel.upi_autopay.generic[0])).toBeVisible();
  await page.getByRole("button", { name: "PhonePe" }).click();
  await expect(page.getByText(g.cancel.upi_autopay.apps.PhonePe[1])).toBeVisible();
  await expect.poll(() => events).toContain('{"event":"cancel_guide_opened","channel":"upi_autopay"}');

  await page.getByRole("button", { name: /This step didn't match/ }).nth(1).click();
  await expect(page.getByRole("heading", { name: "What went wrong with step 2?" })).toBeVisible();
  await page.getByLabel("The step is wrong").check();
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText("Thanks. We use this to fix the steps.")).toBeVisible();
  await expect.poll(() => events).toContain('{"event":"step_feedback","channel":"upi_autopay","app":"PhonePe","step":2,"option":"step_wrong"}');

  for (const channel of ["card_si", "nach_ecs"]) {
    await page.getByRole("link", { name: "← Back to list" }).click();
    const item = items.find((i) => i.channel === channel)!;
    await open(page, item, "Cancel");
    await expect(page.getByText(g.cancel[channel].where)).toBeVisible();
    await expect(page.getByRole("button", { name: "PhonePe" })).toHaveCount(0);
  }
});

test("a cancellation date before the last debit shows the danger chip and Dispute these debits; a future date is refused", async ({ page }) => {  // E04-REQ-09
  const items = await report(page);
  const item = items.find((i) => i.channel === "card_si" && i.amounts.length > 2)!;
  await open(page, item, "Cancel");
  const first = item.amounts[0].date;
  await page.getByLabel("Date you cancelled").fill(first);
  await page.getByRole("button", { name: "Check for later debits" }).click();
  await expect(page.getByText("Charged after you cancelled").first()).toBeVisible();
  await expect(page.getByText(/debit\(s\) after/).first()).toBeVisible();
  await page.getByRole("button", { name: "Dispute these debits" }).click();
  await expect(page.getByRole("heading", { name: "Dispute this payment" })).toBeVisible();

  await page.getByRole("link", { name: "← Back to list" }).click();
  await open(page, item, "Cancel");
  await page.getByLabel("Date you cancelled").fill("2999-01-01");
  await page.getByRole("button", { name: "Check for later debits" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Pick today or an earlier date." })).toBeVisible();
});

test("Dispute on a duplicate holds the narration, both dates and amounts, and the bank-decides note stays above it", async ({ page }) => {  // E04-REQ-04, 14, 11
  const items = await report(page);
  const dup = items.find((i) => i.flags.some((f) => f.type === "duplicate"))!;
  expect(dup).toBeTruthy();
  const events: string[] = [];
  page.on("request", (r) => r.url().endsWith("/events") && events.push(r.postData() ?? ""));
  await open(page, dup, "Dispute");
  const note = page.getByText("The bank decides every dispute.");
  await expect(note).toBeVisible();

  const text = page.getByLabel("Message to your bank");
  const body = await text.inputValue();
  expect(body).toContain(dup.raw_narration);
  expect(body).toContain("Two debits fell in one billing cycle.");
  expect(body).toContain("[your account number]");
  const dates = dup.flags.find((f) => f.type === "duplicate")!.detail.match(/\d{4}-\d{2}-\d{2}/g)!;
  for (const d of dates) expect(body).toContain(`${d} · Rs ${dup.amounts.find((a) => a.date === d)!.amount}`);

  await expect(page.getByRole("button", { name: "Copy message" })).toBeDisabled();
  await page.getByRole("button", { name: "HDFC Bank" }).click();
  await expect(note).toBeVisible();
  await expect(page.getByRole("button", { name: "Copy message" })).toBeEnabled();
  await expect(page.getByRole("link", { name: /Find your bank's grievance page/ })).toBeVisible(); // link is null in the content file
  await expect(text).toHaveValue(/HDFC Bank customer support/);

  await text.fill(body + "\nMy own line.");
  await page.getByRole("button", { name: "SBI" }).click();
  await expect(text).toHaveValue(/My own line\./); // edits survive a bank change
  await expect(text).toHaveValue(/To: SBI customer support/); // and the bank line follows the picker

  await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.getByRole("button", { name: "Copy message" }).click();
  await expect(page.getByText(/Next: paste it into your bank/)).toBeVisible();
  await page.getByRole("link", { name: /Find your bank's grievance page/ }).evaluate((a) => a.addEventListener("click", (e) => e.preventDefault()));
  await page.getByRole("link", { name: /Find your bank's grievance page/ }).click();
  await expect.poll(() => events).toContain('{"event":"dispute_copied","bank":"sbi"}');
  await expect.poll(() => events).toContain('{"event":"grievance_opened","bank":"sbi"}');
});

test("changing a step in the content file changes the guide without a code change", async ({ page }) => {  // E04-REQ-15
  const original = readFileSync(GUIDANCE, "utf8");
  try {
    const g = JSON.parse(original);
    g.cancel.card_si.generic[0] = "ZZ test step from the content file.";
    writeFileSync(GUIDANCE, JSON.stringify(g, null, 2));
    const items = await report(page);
    await open(page, items.find((i) => i.channel === "card_si")!, "Cancel");
    await expect(page.getByText("ZZ test step from the content file.")).toBeVisible();
  } finally {
    writeFileSync(GUIDANCE, original);
  }
});
