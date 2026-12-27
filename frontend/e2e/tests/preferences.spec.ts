import { test, expect } from "@playwright/test";

const TEXT = `We collect personal information such as your name and email address.
We share your personal data with third-party advertising partners.
Your subscription will renew automatically unless you cancel before the renewal date.
You agree to binding arbitration for all disputes.`;

test.describe("Saved report preferences", () => {
  test("applies saved defaults to the results export, rights letter, and priority lens", async ({
    page,
  }) => {
    const email = `e2e_prefs_${Date.now()}@example.com`;
    const password = "password123";

    await page.goto("/login");
    await page.getByRole("button", { name: "Create an account" }).click();
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password").fill(password);
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page.getByRole("link", { name: "Preferences" }).first()).toBeVisible();

    await page.goto("/preferences");
    await expect(
      page.getByRole("heading", { name: "Report preferences" })
    ).toBeVisible();
    await page.getByLabel("Default export format").selectOption("txt");
    await page.getByLabel("Default rights framework").selectOption("pipeda");
    await page.getByRole("button", { name: "Disputes & liability" }).click();
    await page.getByRole("button", { name: "Content & ownership" }).click();
    await page.getByRole("button", { name: "Exit & changes" }).click();
    await page.getByRole("button", { name: "Save preferences" }).click();
    await expect(page.getByText("Report preferences saved")).toBeVisible();
    await expect(page.getByText(/Last saved/i)).toBeVisible();

    await page.goto("/");
    await page.getByRole("button", { name: /Paste Text/ }).click();
    await page.getByPlaceholder(/Terms & Conditions text here/).fill(TEXT);
    await page.getByRole("button", { name: /Analyze Text/ }).click();
    await expect(page).toHaveURL(/\/results\/\d+/);

    // Saved export format drives the dashboard download button.
    await expect(
      page.getByRole("button", { name: "Download TXT" })
    ).toBeVisible();

    // Saved rights framework pre-selects the letter dialog.
    await page.getByRole("button", { name: /Generate a rights request/i }).click();
    await expect(page.getByLabel("Framework")).toHaveValue("pipeda");
    await page.getByRole("button", { name: "Cancel", exact: true }).click();

    // Saved lens priorities seed the priority lens.
    const lensRegion = page.getByRole("region", { name: "Priority lens" });
    await expect(lensRegion.getByRole("button", { name: "Privacy & data" })).toHaveAttribute(
      "aria-pressed",
      "true"
    );
    await expect(lensRegion.getByRole("button", { name: "Money & renewal" })).toHaveAttribute(
      "aria-pressed",
      "true"
    );
    await expect(
      lensRegion.getByRole("button", { name: "Disputes & liability" })
    ).toHaveAttribute("aria-pressed", "false");
    await expect(
      lensRegion.getByRole("button", { name: "Content & ownership" })
    ).toHaveAttribute("aria-pressed", "false");
    await expect(lensRegion.getByRole("button", { name: "Exit & changes" })).toHaveAttribute(
      "aria-pressed",
      "false"
    );
  });
});
