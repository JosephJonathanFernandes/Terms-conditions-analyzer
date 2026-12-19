import { describe, it, expect, afterEach, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { VerifyReceiptPage } from "@/pages/VerifyReceiptPage";
import { api } from "@/services/api";

const receipt = {
  receipt_version: 1,
  issued_at: "2026-12-13T00:00:00+00:00",
  analysis_id: 42,
  grade: "A",
  score: 90,
  clause_count: 4,
  document_sha256: "a".repeat(64),
  signature: "f".repeat(64),
};

describe("VerifyReceiptPage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("rejects invalid JSON before calling the API", async () => {
    const spy = vi.spyOn(api, "verifyReceipt");
    render(<VerifyReceiptPage />);

    fireEvent.change(screen.getByLabelText(/receipt json/i), {
      target: { value: "not-json" },
    });
    fireEvent.click(screen.getByRole("button", { name: /verify receipt/i }));

    expect(
      await screen.findByText(/does not look like valid JSON/i)
    ).toBeInTheDocument();
    expect(spy).not.toHaveBeenCalled();
  });

  it("shows verified details for a valid receipt", async () => {
    const spy = vi.spyOn(api, "verifyReceipt").mockResolvedValue({
      valid: true,
      reason: "Signature verified. This receipt was issued by this ClauseClear server and has not been edited.",
      issued_at: receipt.issued_at,
      analysis_id: 42,
      grade: "A",
      score: 90,
      clause_count: 4,
      document_sha256: receipt.document_sha256,
    } as any);
    render(<VerifyReceiptPage />);

    fireEvent.change(screen.getByLabelText(/receipt json/i), {
      target: { value: JSON.stringify(receipt) },
    });
    fireEvent.click(screen.getByRole("button", { name: /verify receipt/i }));

    expect(await screen.findByText("Receipt verified")).toBeInTheDocument();
    expect(spy).toHaveBeenCalledWith(receipt);
    expect(screen.getByText("A (90/100)")).toBeInTheDocument();
    expect(screen.getByText("42")).toBeInTheDocument();
    expect(screen.getByText("4")).toBeInTheDocument();
    expect(screen.getByText(receipt.document_sha256)).toBeInTheDocument();
    expect(screen.getByText(/signature verified/i)).toBeInTheDocument();
  });

  it("shows the reason when a receipt is tampered with", async () => {
    vi.spyOn(api, "verifyReceipt").mockResolvedValue({
      valid: false,
      reason: "Signature does not match. The receipt was edited or was issued by a different server.",
    });
    render(<VerifyReceiptPage />);

    fireEvent.change(screen.getByLabelText(/receipt json/i), {
      target: { value: JSON.stringify({ ...receipt, grade: "A+" }) },
    });
    fireEvent.click(screen.getByRole("button", { name: /verify receipt/i }));

    expect(await screen.findByText("Receipt could not be verified")).toBeInTheDocument();
    expect(screen.getByText(/signature does not match/i)).toBeInTheDocument();
    expect(screen.queryByText(/document sha-256/i)).not.toBeInTheDocument();
  });

  it("surfaces a network error", async () => {
    vi.spyOn(api, "verifyReceipt").mockRejectedValue(new Error("Request failed (500)"));
    render(<VerifyReceiptPage />);

    fireEvent.change(screen.getByLabelText(/receipt json/i), {
      target: { value: JSON.stringify(receipt) },
    });
    fireEvent.click(screen.getByRole("button", { name: /verify receipt/i }));

    await waitFor(() => {
      expect(screen.getByText("Request failed (500)")).toBeInTheDocument();
    });
    expect(
      screen.queryByText("Receipt could not be verified")
    ).not.toBeInTheDocument();
  });
});
