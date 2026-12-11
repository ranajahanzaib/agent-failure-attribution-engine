import { expect, test } from "@playwright/test";

test("loads the trace workbench and evidence-linked findings", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Trace where the failure traveled." })).toBeVisible();
  await expect(page.getByText("Execution dependency graph")).toBeVisible();
  await expect(page.getByText("Failure findings")).toBeVisible();
  await expect(page.getByRole("region", { name: "Trace event table" })).toBeVisible();
  await expect(page.getByText("Cascade measurements")).toBeVisible();
});
