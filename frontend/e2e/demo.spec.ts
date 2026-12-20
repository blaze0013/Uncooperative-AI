import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";

// Test-only fixture stays outside src and never enters the browser bundle.
const fixture = JSON.parse(
  readFileSync("../backend/app/challenges/total_off_by_one.json", "utf8"),
) as {
  reference_fix: string;
  diagnosis_private: string;
  hints: Record<string, string>;
};

test("offline demo through the actual editor and WebSocket", async ({
  page,
}) => {
  const errors: string[] = [];
  const frames: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("websocket", (ws) =>
    ws.on("framereceived", (event) => frames.push(String(event.payload))),
  );
  await page.goto("/");
  await expect(page.getByText("Connected", { exact: true })).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Think it through." }),
  ).toBeVisible();
  await expect(page.locator(".monaco-editor")).toBeVisible();
  await page.screenshot({
    path: "../.artifacts/workspace.png",
    fullPage: true,
  });
  await page.getByRole("switch", { name: "Demo mode" }).click();
  await expect(
    page.getByRole("button", { name: "Play next step (1/7)" }),
  ).toBeEnabled();
  await page.getByRole("button", { name: "Play next step (1/7)" }).click();
  await expect(
    page.getByText("I will help you test your reasoning.", { exact: false }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Play next step (2/7)" }).click();
  await expect(page.locator(".evidence.refuted")).toBeVisible();
  await expect(page.locator(".counterexample")).toContainText("[7]");
  await expect(page.locator(".counterexample")).toContainText("IndexError");
  await page.getByRole("button", { name: "Play next step (3/7)" }).click();
  await expect(page.locator(".trap-banner")).toBeVisible();
  await expect(page.locator(".score-bar strong").first()).toContainText("15");
  await page.getByRole("button", { name: "Play next step (4/7)" }).click();
  await expect(page.locator(".score-bar strong").first()).toContainText("30");
  await expect(page.locator(".trap-result")).toContainText(
    "You questioned the tutor",
  );
  await page.getByRole("button", { name: "Play next step (5/7)" }).click();
  await expect(page.locator(".score-bar strong").nth(1)).toContainText("6");
  await page.getByRole("button", { name: "Play next step (6/7)" }).click();
  await expect(page.locator(".error-banner")).toContainText("40");
  await page.screenshot({
    path: "../.artifacts/demo-evidence.png",
    fullPage: true,
  });
  await page
    .getByRole("button", { name: "Submit Repair", exact: true })
    .click();
  await expect(page.locator(".repair-result.failed")).toBeVisible();
  const editor = page.locator(".monaco-editor textarea").first();
  await editor.focus();
  await page.keyboard.press("Control+Home");
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("End");
  await page.keyboard.press("ArrowLeft");
  await page.keyboard.press("ArrowLeft");
  for (let i = 0; i < 4; i++) await page.keyboard.press("Shift+ArrowLeft");
  await page.keyboard.press("Backspace");
  await page
    .getByRole("button", { name: "Submit Repair", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "You earned the answer." }),
  ).toBeVisible();
  await expect(page.locator(".repair-result.passed")).toBeVisible();
  await page.screenshot({
    path: "../.artifacts/demo-report.png",
    fullPage: true,
  });
  expect(errors).toEqual([]);
  const received = frames.join("\n");
  for (const key of [
    "reference_fix",
    "hidden_tests",
    "regression_tests",
    "diagnosis_private",
    "false_claim",
  ])
    expect(received).not.toContain(key);
  expect(received).not.toContain(
    JSON.stringify(fixture.reference_fix).slice(1, -1),
  );
  expect(received).not.toContain(fixture.hints["4"]);
  expect(received).not.toContain(fixture.hints["5"]);
  expect(received).not.toContain(fixture.diagnosis_private);
});

test("normal session denies a skipped hint and can switch challenges", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByText("Connected", { exact: true })).toBeVisible();
  await expect(page.getByTestId("hint-step-3")).toContainText(
    "Unlock level 2 first",
  );
  await page.getByTestId("hint-step-3").click();
  await expect(page.locator(".error-banner")).toContainText(
    "Unlock hints in order",
  );
  await page.getByTestId("test-singleton").click();
  await expect(page.getByTestId("singleton-console-result")).toContainText(
    "IndexError",
  );
  await expect(page.locator(".score-bar strong").first()).toContainText("0");
  await expect(page.locator(".evidence")).toHaveCount(0);
  await page.getByLabel("Choose a challenge").selectOption("average");
  await expect(page.locator(".challenge-brief")).toContainText(
    "arithmetic mean",
  );
  await page
    .getByRole("textbox", { name: "Your hypothesis" })
    .fill("it crashes for an empty list");
  await page.getByRole("button", { name: "Send hypothesis" }).click();
  await expect(page.locator(".evidence.supported")).toBeVisible();
  await expect(page.locator(".score-bar strong").first()).toContainText("15");
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
});

test("reopens a previous demo session from the history sidebar with score and evidence restored", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByText("Connected", { exact: true })).toBeVisible();
  await page.getByRole("switch", { name: "Demo mode" }).click();
  await expect(
    page.getByRole("button", { name: "Play next step (1/7)" }),
  ).toBeEnabled();
  await page.getByRole("button", { name: "Play next step (1/7)" }).click();
  await page.getByRole("button", { name: "Play next step (2/7)" }).click();
  await expect(page.locator(".evidence.refuted")).toBeVisible();
  await page.getByRole("button", { name: "Play next step (3/7)" }).click();
  await expect(page.locator(".score-bar strong").first()).toContainText("15");
  await expect(page.locator(".evidence.supported")).toBeVisible();

  const firstItem = page.locator(".history-card.active");
  const firstTestId = await firstItem.getAttribute("data-testid");
  expect(firstTestId).toBeTruthy();

  await page.getByTestId("new-challenge-btn").click();
  await page
    .getByRole("dialog", { name: "New Challenge" })
    .getByRole("button", { name: /Nothing to average/i })
    .click();
  await expect(page.locator(".challenge-brief")).toContainText(
    "arithmetic mean",
  );
  await expect(page.locator(".score-bar strong").first()).toContainText("0");

  await page.getByTestId(firstTestId!).locator(".history-card-btn").click();
  await expect(page.locator(".score-bar strong").first()).toContainText("15");
  await expect(page.locator(".evidence.refuted")).toBeVisible();
  await expect(page.locator(".evidence.supported")).toBeVisible();
  await expect(page.getByTestId("evidence-interpreted").first()).toContainText(
    "inputs:",
  );

  for (const vp of [
    { width: 1920, height: 1080 },
    { width: 1366, height: 768 },
  ]) {
    await page.setViewportSize(vp);
    const box = await page.getByTestId("submit-repair").boundingBox();
    expect(box).not.toBeNull();
    expect(box!.y + box!.height).toBeLessThanOrEqual(vp.height);
  }
});

test("page refresh resumes the current session without creating a new one", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByText("Connected", { exact: true })).toBeVisible();
  await page
    .getByRole("textbox", { name: "Your hypothesis" })
    .fill("it never goes out of bounds");
  await page.getByRole("button", { name: "Send hypothesis" }).click();
  await expect(page.locator(".evidence.refuted")).toBeVisible();

  const beforeRes = await page.request.get("/api/sessions");
  expect(beforeRes.ok()).toBe(true);
  const beforeCount = (await beforeRes.json()).length;

  await page.reload();
  await expect(page.getByText("Connected", { exact: true })).toBeVisible();
  await expect(page.locator(".evidence.refuted")).toBeVisible();
  await expect(page.getByText("it never goes out of bounds")).toBeVisible();
  await expect(page.getByTestId("hypothesis-input")).toBeEnabled();
  await page
    .getByTestId("hypothesis-input")
    .fill("for a one-element list it reads index 1");
  await page.getByTestId("send-hypothesis").click();
  await expect(page.locator(".evidence.supported")).toBeVisible();
  await expect(page.locator(".score-bar strong").first()).toContainText("15");

  const afterRes = await page.request.get("/api/sessions");
  expect(afterRes.ok()).toBe(true);
  const afterCount = (await afterRes.json()).length;
  expect(afterCount).toBe(beforeCount);
});

test("history sidebar stays fixed with profile pinned while main column scrolls", async ({
  page,
}) => {
  for (const cid of [
    "total_off_by_one",
    "average",
    "find_max",
    "factorial",
    "countdown_sum",
  ]) {
    const res = await page.request.post("/api/sessions", {
      data: { challenge_id: cid, demo_mode: false },
    });
    expect(res.ok()).toBe(true);
  }

  await page.goto("/");
  await expect(page.getByText("Connected", { exact: true })).toBeVisible();

  for (const vp of [
    { width: 1440, height: 900 },
    { width: 1920, height: 1080 },
    { width: 1280, height: 600 },
  ]) {
    await page.setViewportSize(vp);
    await page.locator(".app-shell").evaluate((el) => {
      el.scrollTop = el.scrollHeight;
    });
    const sidebarBox = await page.locator(".history-sidebar").boundingBox();
    const profileBox = await page.locator(".sidebar-footer").boundingBox();
    expect(sidebarBox).not.toBeNull();
    expect(profileBox).not.toBeNull();
    expect(Math.round(sidebarBox!.y)).toBe(0);
    expect(profileBox!.y).toBeGreaterThanOrEqual(0);
    expect(profileBox!.y + profileBox!.height).toBeLessThanOrEqual(
      vp.height + 1,
    );
  }

  await page.getByTestId("sidebar-toggle").click();
  const collapsedBox = await page.locator(".history-sidebar").boundingBox();
  expect(collapsedBox).not.toBeNull();
  expect(Math.round(collapsedBox!.y)).toBe(0);
});
