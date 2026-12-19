import { test, expect } from "@playwright/test";
import fs from "node:fs";

const TEXT = `We collect personal information such as your name, email address, and device data.
We may share your personal data with third-party advertising partners and data brokers.
Your subscription will renew automatically unless you cancel before the renewal date.
You agree to binding arbitration for all disputes.
Our liability is limited to the amount you paid in the last twelve months.
We may change these terms at any time without notice.
We retain your personal data for 24 months after your account is closed.`;

test.describe("Terms Receipts and Priority Lens", () => {
  test("downloads a signed receipt, verifies it publicly, and detects tampering", async ({
    page,
  }) => {
    await page.goto("/");
    await page.getByRole("button", { name: /Paste Text/ }).click();
    await page.getByPlaceholder(/Terms & Conditions text here/).fill(TEXT);
    await page.getByRole("button", { name: /Analyze Text/ }).click();
    await expect(page).toHaveURL(/\/results\/\d+/);

    // Compound risks cite the clauses that triggered them.
    await expect(page.getByRole("heading", { name: "Risks that compound" })).toBeVisible();
    await expect(
      page.getByText("No practical path to challenge a charge")
    ).toBeVisible();

    // Priority lens scores the same evidence around user-chosen priorities.
    await expect(page.getByRole("heading", { name: "Priority lens" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Privacy & data" })).toHaveAttribute(
      "aria-pressed",
      "true"
    );
    await page.getByRole("button", { name: "Content & ownership" }).click();
    await expect(page.getByRole("button", { name: "Content & ownership" })).toHaveAttribute(
      "aria-pressed",
      "false"
    );

    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.getByRole("button", { name: /Download receipt/i }).click(),
    ]);
    const filePath = await download.path();
    expect(filePath).toBeTruthy();
    const receipt = JSON.parse(fs.readFileSync(filePath as string, "utf-8"));
    expect(receipt.receipt_version).toBe(1);
    expect(receipt.analysis_id).toBeGreaterThan(0);
    expect(receipt.signature).toMatch(/^[a-f0-9]{64}$/);
    expect(receipt.document_sha256).toMatch(/^[a-f0-9]{64}$/);

    // Public verification page: no account required.
    await page.goto("/verify");
    await page.getByLabel(/Receipt JSON/i).fill(JSON.stringify(receipt));
    await page.getByRole("button", { name: /Verify receipt/i }).click();
    await expect(page.getByRole("heading", { name: "Receipt verified" })).toBeVisible();
    const result = page.getByRole("region", { name: "Verification result" });
    await expect(result.getByText(receipt.document_sha256)).toBeVisible();

    // A tampered receipt fails verification with an explanation.
    await page.getByLabel(/Receipt JSON/i).fill(JSON.stringify({ ...receipt, grade: "Z" }));
    await page.getByRole("button", { name: /Verify receipt/i }).click();
    await expect(
      page.getByRole("heading", { name: "Receipt could not be verified" })
    ).toBeVisible();
    await expect(page.getByText(/Signature does not match/i)).toBeVisible();
  });
});
