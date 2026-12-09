import { expect, test, type Page } from "@playwright/test";
import path from "node:path";

const CSV = path.resolve(__dirname, "../../../eval/golden/hdfc/statement.csv");
const DAY = 86_400_000;
const T0 = Date.now();
const at = (days: number) => new Date(T0 + days * DAY);

type Item = { id: string; merchant: string; channel: string; amounts: { date: string }[] };

async function report(page: Page): Promise<Item[]> {
  const body = page.waitForResponse((r) => r.url().endsWith("/recurring") && r.ok());
  await page.goto("/");
  await page.getByRole("button", { name: "I agree" }).click();
  await page.getByLabel(/Choose statements/).setInputFiles(CSV);
  await page.getByRole("link", { name: "See your report" }).click();
  return (await (await body).json()).items;
}

const records = (page: Page) => page.evaluate(() => JSON.parse(localStorage.getItem("autopay.reminders") ?? "[]"));

async function markCancel(page: Page, item: Item) {
  const card = page.locator(`#card-${item.id}`);
  await card.getByRole("radio", { name: "Cancel" }).click();
  await expect(card.getByRole("radio", { name: "Cancel" })).toBeChecked();
  await expect.poll(() => records(page)).toHaveLength(1);
}

test("marking Cancel keeps one record of key, merchant, channel and dates only; clearing it removes it", async ({ page }) => {  // E04-REQ-16, INV-8
  const items = await report(page);
  const item = items.find((i) => i.channel === "upi_autopay")!;
  await markCancel(page, item);
  const [r] = await records(page);
  expect(Object.keys(r).sort()).toEqual(["channel", "key", "marked", "merchant"]);
  expect(JSON.stringify(r)).not.toMatch(/UPI-AUTOPAY|\d+\.\d\d/); // no narration, no amount
  await page.locator(`#card-${item.id}`).getByRole("radio", { name: "Cancel" }).click(); // tap again clears it
  await expect.poll(() => records(page)).toHaveLength(0);
});

test("the card shows at 8 days, not at 6, and Yes removes the record and counts it", async ({ page }) => {  // E04-REQ-07, 11
  const items = await report(page);
  const item = items.find((i) => i.channel === "upi_autopay")!;
  await markCancel(page, item);
  const events: string[] = [];
  page.on("request", (r) => r.url().endsWith("/events") && events.push(r.postData() ?? ""));

  await page.clock.setFixedTime(at(6));
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Did cancelling .* work\?/ })).toHaveCount(0);

  await page.clock.setFixedTime(at(8));
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Did cancelling .* work\?/ })).toBeVisible();
  await expect(page.getByText("Kept on this device only. We never see it.")).toBeVisible();
  await page.getByRole("button", { name: /Yes, it stopped/ }).click();
  await expect(page.getByText("Good. We have removed this reminder.")).toBeVisible();
  expect(await records(page)).toHaveLength(0);
  await expect.poll(() => events).toContain('{"event":"cancellation_confirmed"}');
});

test("No keeps the record, logs it and the next report prefills the cancellation date; Not yet snoozes 3 days", async ({ page }) => {  // E04-REQ-07
  const items = await report(page);
  const item = items.find((i) => i.channel === "card_si")!;
  await markCancel(page, item);
  const marked = (await records(page))[0].marked;
  const events: string[] = [];
  page.on("request", (r) => r.url().endsWith("/events") && events.push(r.postData() ?? ""));

  await page.clock.setFixedTime(at(8));
  await page.goto("/");
  await page.getByRole("button", { name: /No, I was charged again/ }).click();
  const nice = new Date(`${marked}T12:00:00`).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
  await expect(page.getByText(`We will check for debits after ${nice}.`)).toBeVisible();
  await expect.poll(() => events).toContain('{"event":"cancellation_failed"}');
  expect(await records(page)).toHaveLength(1);

  await page.getByRole("link", { name: "Upload statement" }).click(); // no reload: a new report in a fresh session
  await page.getByRole("button", { name: "I agree" }).click();
  await page.getByLabel(/Choose statements/).setInputFiles(CSV);
  await page.getByRole("link", { name: "See your report" }).click();
  await page.locator(`#card-${item.id}`).getByRole("radio", { name: "Cancel" }).click();
  await page.locator(`#card-${item.id}`).getByRole("link", { name: "See details" }).click();
  await expect(page.getByLabel(/Date you cancelled/)).toHaveValue(marked);
  await page.getByLabel(/Date you cancelled/).fill(item.amounts.map((a) => a.date).sort()[0]); // Flow 5 to the end: debits after it show Charged after you cancelled
  await page.getByRole("button", { name: "Check for later debits" }).click();
  await expect(page.getByText("Charged after you cancelled").first()).toBeVisible();

  await page.clock.setFixedTime(at(12)); // the No answer snoozed it for 3 days, so it is due again
  await page.goto("/");
  await page.getByRole("button", { name: /I haven't cancelled yet/ }).click();
  await expect(page.getByText("No problem. We will ask again in 3 days.")).toBeVisible();
  const [r] = await records(page);
  expect(r.snoozed).toBeTruthy();
  await page.clock.setFixedTime(at(13)); // still inside the snooze (asked at day 12, snoozed to day 15)
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Did cancelling .* work\?/ })).toHaveCount(0);
  await page.clock.setFixedTime(at(16));
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Did cancelling .* work\?/ })).toBeVisible();
});

test("blocked storage turns the switch off and disabled, and Cancel still works", async ({ page }) => {  // E04-REQ-16
  await page.addInitScript(() => {
    Storage.prototype.setItem = () => { throw new Error("blocked"); };
  });
  const items = await report(page);
  const item = items.find((i) => i.channel === "upi_autopay")!;
  const card = page.locator(`#card-${item.id}`);
  await card.getByRole("radio", { name: "Cancel" }).click();
  await expect(card.getByRole("radio", { name: "Cancel" })).toBeChecked();
  await card.getByRole("link", { name: "See details" }).click();
  await expect(page.getByLabel("Remind me in 7 days")).toBeDisabled();
  await expect(page.getByText("Your browser blocks reminders. Set a calendar reminder for 7 days.")).toBeVisible();
  await expect(page.getByRole("heading", { name: /How to stop/ })).toBeVisible();
});

test("more than 3 due items show 3 and a more link; Clear all reminders empties them", async ({ page }) => {  // E04-REQ-07
  await page.goto("/");
  await page.evaluate(() => {
    const day = "2026-01-01";
    localStorage.setItem("autopay.reminders", JSON.stringify([1, 2, 3, 4].map((n) => ({ key: `k${n}`, merchant: `Merchant ${n}`, channel: "other", marked: day }))));
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Did cancelling/ })).toHaveCount(3);
  await page.getByRole("button", { name: "1 more" }).click();
  await expect(page.getByRole("heading", { name: /Did cancelling/ })).toHaveCount(4);
  await page.getByRole("button", { name: "Clear all reminders" }).click();
  await page.getByRole("button", { name: "Keep them" }).click(); // nothing is cleared until confirmed
  await expect(page.getByRole("button", { name: "Clear all reminders" })).toBeVisible();
  await page.getByRole("button", { name: "Clear all reminders" }).click();
  await page.getByRole("button", { name: "Yes, clear" }).click();
  await expect(page.getByText("Reminders cleared.")).toBeVisible();
  expect(await records(page)).toHaveLength(0);
});

test("switching reminders off for one item leaves the others on, and a later Cancel respects it", async ({ page }) => {
  const items = await report(page);
  const [a, b] = [items.find((i) => i.channel === "upi_autopay")!, items.find((i) => i.channel === "card_si")!];
  await markCancel(page, a);
  await page.locator(`#card-${b.id}`).getByRole("radio", { name: "Cancel" }).click();
  await expect.poll(() => records(page)).toHaveLength(2);
  await page.locator(`#card-${a.id}`).getByRole("link", { name: "See details" }).click();
  await page.getByLabel("Remind me in 7 days").uncheck();
  await expect.poll(async () => (await records(page)).map((r: { key: string }) => r.key)).toEqual([b.id]);
  await page.getByRole("link", { name: "← Back to list" }).click();
  const card = page.locator(`#card-${a.id}`);
  await card.getByRole("radio", { name: "Cancel" }).click(); // clear
  await card.getByRole("radio", { name: "Cancel" }).click(); // mark again
  await expect(card.getByRole("radio", { name: "Cancel" })).toBeChecked();
  expect((await records(page)).map((r: { key: string }) => r.key)).toEqual([b.id]);
});
