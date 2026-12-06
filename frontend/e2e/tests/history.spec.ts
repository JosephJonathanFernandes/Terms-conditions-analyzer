import { test, expect } from "@playwright/test";

test.describe("History", () => {
  test("redirects anonymous visitors to sign in", async ({ page }) => {
    await page.goto("/history");
    await expect(page).toHaveURL(/\/login/);
    await expect(page.getByRole("heading", { name: "Welcome back" })).toBeVisible();
  });
});
