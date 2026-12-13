import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("follow a run, reconnect, inspect files and download the archive", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "New run" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Project").selectOption("expenses");
  await dialog.getByRole("button", { name: "Start demo" }).click();
  await expect(page.getByText("Reading project brief")).toBeVisible();
  if (!process.env.FORGE_VIDEO) await page.reload();
  await expect(page.getByText("Implementing monthly totals")).toBeVisible({ timeout: 20000 });
  if (process.env.FORGE_SCREENSHOTS) {
    await page.screenshot({ path: "../docs/workbench.png" });
  }
  await page.getByRole("button", { name: /^Manager/ }).click();
  await expect(page.getByLabel("Filter by agent")).toHaveValue("Manager");
  await expect(page.getByText("Implementing monthly totals")).toHaveCount(0);
  await page.getByLabel("Filter by agent").selectOption("");
  await expect(page.getByText("Project ready for download")).toBeVisible({ timeout: 20000 });
  await page.getByRole("button", { name: "Files", exact: true }).click();
  await expect(page.locator("pre")).toContainText("def totals");
  await page.getByRole("button", { name: "Tests", exact: true }).click();
  await expect(page.getByText(/Ran 3 tests/)).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download ZIP" }).click();
  const zip = await download;
  expect(zip.suggestedFilename()).toMatch(/^agentforge-.+\.zip$/);
  const contents = await readFile(await zip.path());
  expect(contents.subarray(0, 4).toString("hex")).toBe("504b0304");
  expect(contents.includes(Buffer.from("test_main.py"))).toBe(true);
});

test("mobile: stop a separate demo, inspect history and check width", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "New run" }).click();
  await page.getByRole("dialog").getByLabel("Project").selectOption("text");
  await page.getByRole("dialog").getByRole("button", { name: "Start demo" }).click();
  await expect(page.getByText("Reading project brief")).toBeVisible();
  if (process.env.FORGE_SCREENSHOTS) {
    await page.screenshot({ path: "../docs/mobile.png", fullPage: true });
  }
  await page.getByRole("button", { name: "Stop", exact: true }).click();
  await expect(page.getByText("Run stopped")).toBeVisible();
  await expect(page.getByRole("link", { name: "Download ZIP" })).toHaveCount(0);
  await page.getByRole("button", { name: "Run history" }).click();
  await expect(page.getByRole("dialog")).toContainText("Text insights CLI");
  await page.keyboard.press("Escape");
  expect(await page.locator("body").evaluate(el => el.scrollWidth <= window.innerWidth)).toBe(true);
});
