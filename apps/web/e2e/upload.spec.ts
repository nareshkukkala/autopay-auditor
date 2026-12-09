import { expect, test, type Page, type Request } from "@playwright/test";
import { readFileSync } from "node:fs";
import path from "node:path";

const GOLDEN = path.resolve(__dirname, "../../../eval/golden/hdfc");
const labels = JSON.parse(readFileSync(path.join(GOLDEN, "labels.json"), "utf8"));
const COUNT = labels.transactions.length;
const LOCKED = path.join(GOLDEN, "statement-locked.pdf");

async function consent(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: "I agree" }).click();
  await expect(page.getByLabel(/Choose statements/)).toBeVisible();
}

function watchUploads(page: Page) {
  const uploads: Request[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/statements")) uploads.push(r);
  });
  return uploads;
}

test("consent text shows before any file picker", async ({ page }) => {  // E02-REQ-03, INV-7
  await page.goto("/");
  await expect(page.getByText(/Purpose/)).toBeVisible();
  await expect(page.getByText(/Retention/)).toBeVisible();
  await expect(page.locator("input[type=file]")).toHaveCount(0);
});

test("locked PDF with the right password uploads without the password", async ({ page }) => {  // E02-REQ-03, INV-1
  // Playwright cannot read a streamed file body, so record what the page itself sends
  await page.addInitScript(() => {
    const w = window as unknown as { __sent: { url: string; fields: string[]; encrypted: boolean }[] };
    w.__sent = [];
    const real = window.fetch;
    window.fetch = async (input, init) => {
      const url = String(input);
      if (url.includes("/statements") && init?.body instanceof FormData) {
        const fields: string[] = [];
        let encrypted = false;
        for (const [k, v] of init.body.entries()) {
          fields.push(k);
          if (typeof v === "string") fields.push(v);
          else {
            fields.push(v.name);
            encrypted = new TextDecoder("latin1").decode(await v.arrayBuffer()).includes("/Encrypt");
          }
        }
        w.__sent.push({ url, fields, encrypted });
      }
      return real(input, init);
    };
  });
  await consent(page);
  await page.setInputFiles("input[type=file]", LOCKED);
  await page.getByLabel(/Password for/).fill(labels.password);
  await page.getByRole("button", { name: "Unlock" }).click();
  await expect(page.getByText(`${COUNT} transactions`)).toBeVisible();
  const sent = await page.evaluate(() => (window as unknown as { __sent: { url: string; fields: string[]; encrypted: boolean }[] }).__sent);
  expect(sent).toHaveLength(1);
  expect(sent[0].encrypted).toBe(false); // the plain PDF was uploaded
  expect(JSON.stringify(sent[0])).not.toContain(labels.password);
});

test("wrong password shows an error and sends no upload", async ({ page }) => {  // E02-REQ-04
  const uploads = watchUploads(page);
  await consent(page);
  await page.setInputFiles("input[type=file]", LOCKED);
  await page.getByLabel(/Password for/).fill("not-the-password");
  await page.getByRole("button", { name: "Unlock" }).click();
  await expect(page.locator("p.error")).toContainText("did not open");
  await expect(page.getByLabel(/Password for/)).toBeVisible();
  expect(uploads).toHaveLength(0);
});

test("wrong password then the right one succeeds and the queue continues", async ({ page }) => {  // E02-REQ-04
  const errors: string[] = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  await consent(page);
  await page.setInputFiles("input[type=file]", [LOCKED, path.join(GOLDEN, "statement.csv")]);
  await page.getByLabel(/Password for/).fill("nope");
  await page.getByRole("button", { name: "Unlock" }).click();
  await expect(page.locator("p.error")).toBeVisible();
  await page.getByLabel(/Password for/).fill(labels.password);
  await page.getByRole("button", { name: "Unlock" }).click();
  await expect(page.getByText(`statement-locked.pdf: ${COUNT} transactions`)).toBeVisible();
  await expect(page.getByText(`statement.csv: ${COUNT} transactions`)).toBeVisible();
  expect(errors.filter((e) => /invalid password/.test(e))).toEqual([]); // a wrong password is not a console error
});

test("a file can be skipped when its password is unknown", async ({ page }) => {
  await consent(page);
  await page.setInputFiles("input[type=file]", [LOCKED, path.join(GOLDEN, "statement.csv")]);
  await page.getByRole("button", { name: "Skip this file" }).click();
  await expect(page.getByText(`statement.csv: ${COUNT} transactions`)).toBeVisible();
  await expect(page.getByText("statement-locked.pdf: skipped")).toBeVisible();
});

test("no session is created before the user agrees", async ({ page }) => {  // INV-7
  const calls: string[] = [];
  page.on("request", (r) => r.url().includes("/sessions") && calls.push(r.method()));
  await page.goto("/");
  await page.waitForTimeout(500);
  expect(calls).toHaveLength(0);
});

test("two files show per-file names and counts; plain files need no password", async ({ page }) => {  // E02-REQ-10
  await consent(page);
  await page.setInputFiles("input[type=file]", [path.join(GOLDEN, "statement.csv"), path.join(GOLDEN, "statement.pdf")]);
  await expect(page.getByText(`statement.csv: ${COUNT} transactions`)).toBeVisible();
  await expect(page.getByText(`statement.pdf: ${COUNT} transactions`)).toBeVisible();
  await expect(page.getByLabel(/Password for/)).toHaveCount(0);
});

test("Delete my data removes the API session", async ({ page, request }) => {  // E02-REQ-10
  let sessionId = "";
  page.on("response", async (r) => {
    if (r.url().endsWith("/sessions") && r.request().method() === "POST") sessionId = (await r.json()).session_id;
  });
  await consent(page);
  await page.setInputFiles("input[type=file]", path.join(GOLDEN, "statement.csv"));
  await expect(page.getByText(`${COUNT} transactions`)).toBeVisible();
  await page.getByRole("button", { name: "Delete my data" }).click();
  await expect(page.getByText("Your data has been deleted.")).toBeVisible();
  await expect(page.getByText(`statement.csv: ${COUNT} transactions`)).toHaveCount(0);
  await expect(page.getByRole("button", { name: "I agree" })).toBeVisible();
  expect((await request.get(`http://localhost:${process.env.E2E_API_PORT ?? "8765"}/sessions/${sessionId}`)).status()).toBe(404);
});

test("a file over 10 MB is refused in the browser without any upload", async ({ page }) => {
  const uploads = watchUploads(page);
  await consent(page);
  await page.setInputFiles("input[type=file]", { name: "big.csv", mimeType: "text/csv", buffer: Buffer.alloc(10 * 1024 * 1024 + 1) });
  await expect(page.getByText("over 10 MB")).toBeVisible();
  expect(uploads).toHaveLength(0);
});
