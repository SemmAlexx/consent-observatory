import { test, expect, type Page } from "@playwright/test";
import fs from "node:fs/promises";

const errors = new WeakMap<Page, string[]>();
test.beforeEach(async ({ page }) => {
  const list: string[] = [];
  errors.set(page, list);
  page.on("pageerror", (error) => list.push(error.message));
  await page.route("**/*", (route) => {
    if (new URL(route.request().url()).origin === "http://127.0.0.1:8899")
      return route.continue();
    list.push("Unexpected external browser request");
    return route.abort();
  });
});
test.afterEach(async ({ page }) => expect(errors.get(page)).toEqual([]));

async function completed(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: /Run history/ }).click();
  await page.getByLabel("Filter history by status").selectOption("completed");
  await page
    .getByRole("button", { name: "Inspect", exact: true })
    .first()
    .click();
  await expect(page.getByTestId("expected-count")).toHaveText("1");
}

test("complete audit, independent choice sessions, evidence and real exports", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Your first audit starts here." }),
  ).toBeVisible();
  const created = page.waitForResponse(
    (response) =>
      response.url().endsWith("/api/runs") &&
      response.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Run first audit", exact: true })
    .click();
  const id = (await (await created).json()).id;
  await expect(page.getByText("Completed", { exact: true })).toBeVisible({
    timeout: 25000,
  });
  await expect(page.getByTestId("expected-count")).toHaveText("1");
  await expect(page.getByTestId("review-count")).toHaveText("1");
  await expect(page.getByTestId("inconclusive-count")).toHaveText("1");
  await expect(
    page.getByRole("link", { name: "HTML report", exact: true }),
  ).toBeVisible();
  const run = await (await request.get("/api/runs/" + id)).json();
  const gated = run.results.targets.find(
    (target: any) => target.id === "gated",
  );
  expect(gated.branches.accept.after.analytics_cookies).toBe(1);
  expect(gated.branches.reject.before.analytics_cookies).toBe(0);
  expect(gated.branches.reject.after.analytics_cookies).toBe(0);
  const raw = JSON.stringify(run);
  for (const marker of [
    "synthetic-session-value",
    "synthetic-analytics-value",
    "synthetic-storage-value",
    "?fixture=",
  ])
    expect(raw).not.toContain(marker);
  await expect(page.locator(".browser-capture")).toBeVisible();
  expect(
    await page
      .locator(".browser-capture")
      .evaluate(
        (img: HTMLImageElement) => img.complete && img.naturalWidth > 0,
      ),
  ).toBe(true);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({ path: "test-results/workspace.png", fullPage: true });
  await page
    .getByRole("button", { name: "Inspect Morrow · Early signal", exact: true })
    .click();
  await page.getByRole("tab", { name: "After reject", exact: true }).click();
  await expect(
    page.getByText("Analytics cookie present after rejection", { exact: true }),
  ).toBeVisible();
  await page
    .getByRole("tab", { name: "Network requests", exact: true })
    .click();
  await expect(
    page.getByText("No requests observed in this phase."),
  ).toBeVisible();
  await page.getByRole("tab", { name: "Cookies", exact: true }).click();
  await expect(page.getByText("ap_analytics", { exact: true })).toBeVisible();
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({ path: "test-results/evidence.png", fullPage: true });
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("link", { name: "HTML report", exact: true }).click();
  const download = await downloadPromise;
  const path = await download.path();
  expect(path).not.toBeNull();
  const html = await fs.readFile(path!, "utf8");
  expect(html).toContain("data:image/png;base64,");
  expect(html).toContain("Known signal observed before choice");
  const csv = await (
    await request.get("/api/runs/" + id + "/files/report.csv")
  ).text();
  expect(csv).toContain("run_status,target,target_status");
  expect(csv.trim().split("\n").length).toBe(13);
  await fs.mkdir("../.artifacts", { recursive: true });
  await fs.writeFile(
    "../.artifacts/e2e-completed-run.json",
    JSON.stringify(run, null, 2),
  );
});

test("CSV import deduplicates valid input and rejects other targets without starting work", async ({
  page,
  request,
}) => {
  await page.goto("/");
  const rows = (await (await request.get("/api/catalog")).json()).targets;
  const before = (await (await request.get("/api/runs")).json()).runs.length;
  await page
    .getByLabel("Import target CSV")
    .setInputFiles({
      name: "demo.csv",
      mimeType: "text/csv",
      buffer: Buffer.from("url\n" + rows[0].url + "\n" + rows[0].url),
    });
  await expect(page.getByRole("status")).toContainText(
    "1 fixtures selected from CSV. 1 duplicate rows omitted.",
  );
  await expect(page.locator("input[type=checkbox]:checked")).toHaveCount(1);
  await page
    .getByLabel("Import target CSV")
    .setInputFiles({
      name: "outside.csv",
      mimeType: "text/csv",
      buffer: Buffer.from("url\nhttps://example.test/do-not-reflect"),
    });
  await expect(page.getByRole("alert")).toContainText("Row 2 is outside");
  await expect(page.getByRole("alert")).not.toContainText("do-not-reflect");
  expect((await (await request.get("/api/runs")).json()).runs.length).toBe(
    before,
  );
  const sample = await (await request.get("/api/demo.csv")).text();
  expect(sample).toContain("127.0.0.1:8899");
});

test("running audits can be cancelled, and a queued cancellation is not executed", async ({
  page,
  request,
}) => {
  const active = await (
    await request.post("/api/runs", {
      data: { target_ids: ["gated", "early", "broken"] },
    })
  ).json();
  await expect
    .poll(
      async () =>
        (await (await request.get("/api/runs/" + active.id)).json()).status,
    )
    .toBe("running");
  const queued = await (
    await request.post("/api/runs", { data: { target_ids: ["gated"] } })
  ).json();
  expect(queued.status).toBe("queued");
  const stopped = await (
    await request.post("/api/runs/" + queued.id + "/cancel", { data: {} })
  ).json();
  expect(stopped.status).toBe("cancelled");
  expect(stopped.results.targets[0].branches).toEqual({});
  await page.goto("/");
  await page.getByRole("button", { name: /Run history/ }).click();
  await page.getByLabel("Filter history by status").selectOption("active");
  await page
    .getByRole("button", { name: "Inspect", exact: true })
    .first()
    .click();
  await page.getByRole("button", { name: "Cancel audit", exact: true }).click();
  await expect
    .poll(
      async () =>
        (await (await request.get("/api/runs/" + active.id)).json()).status,
      { timeout: 15000 },
    )
    .toBe("cancelled");
  const final = await (await request.get("/api/runs/" + active.id)).json();
  expect(final.progress.completed_branches).toBeLessThan(
    final.progress.total_branches,
  );
  expect(
    final.results.targets.some((target: any) => target.status === "running"),
  ).toBe(false);
  await expect(page.getByText("Cancelled", { exact: true })).toBeVisible();
});

test("history survives a page reload and can filter and inspect completed runs", async ({
  page,
}) => {
  await page.goto("/");
  await page.reload();
  await completed(page);
  await expect(page.getByTestId("review-count")).toHaveText("1");
});

test("catalog links open actual local fixtures", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Fixture catalog/ }).click();
  await expect(
    page.getByRole("link", { name: /Open local fixture/ }),
  ).toHaveCount(3);
  const popupPromise = page.waitForEvent("popup");
  await page
    .getByRole("link", { name: /Open local fixture/ })
    .first()
    .click();
  const popup = await popupPromise;
  await expect(popup.getByText("No consent choice recorded.")).toBeVisible();
  await expect(
    popup.getByRole("button", { name: "Accept optional" }),
  ).toBeVisible();
  await popup.close();
});

test("a failed submission is not automatically replayed", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Run audit", exact: true }),
  ).toBeEnabled();
  const before = (await (await request.get("/api/runs")).json()).runs.length;
  let posts = 0;
  await page.route("**/api/runs", (route) => {
    if (route.request().method() === "POST") {
      posts++;
      return route.abort();
    }
    return route.continue();
  });
  await page.getByRole("button", { name: "Run audit", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText(
    "Refresh history before repeating",
  );
  await page.waitForTimeout(1600);
  expect(posts).toBe(1);
  expect((await (await request.get("/api/runs")).json()).runs.length).toBe(
    before,
  );
});

for (const width of [320, 390, 768, 1440])
  test(`responsive evidence workspace at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await completed(page);
    await page
      .getByRole("button", {
        name: "Inspect Morrow · Early signal",
        exact: true,
      })
      .click();
    await page.getByRole("tab", { name: "After reject", exact: true }).click();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    const actions = await page
      .getByRole("button", { name: "Run audit", exact: true })
      .boundingBox();
    expect(actions!.x).toBeGreaterThanOrEqual(0);
    expect(actions!.x + actions!.width).toBeLessThanOrEqual(width);
    if (width === 390) {
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.screenshot({
        path: "test-results/mobile.png",
        fullPage: true,
      });
    }
  });
