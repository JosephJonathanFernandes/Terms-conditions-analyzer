import { test, expect } from "@playwright/test";

test.describe("Comparison", () => {
  test("shows the version comparison page", async ({ page }) => {
    await page.goto("/compare");
    await expect(
      page.getByRole("heading", { name: "Compare Versions" })
    ).toBeVisible();
    await expect(
      page.getByText(/See exactly which clauses were added, removed, or rewritten/)
    ).toBeVisible();
  });
});
