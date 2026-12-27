import { describe, it, expect, beforeEach, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { PreferencesPage } from "@/pages/PreferencesPage";
import { api } from "@/services/api";
import { toast } from "@/components/ui/toast";
import type { ReportPreferences } from "@/types";

vi.mock("@/services/api", () => ({
  api: {
    getReportPreferences: vi.fn(),
    updateReportPreferences: vi.fn(),
  },
}));

vi.mock("@/components/ui/toast", () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
    warning: vi.fn(),
    info: vi.fn(),
    promise: vi.fn(),
  },
}));

const savedPreferences: ReportPreferences = {
  default_format: "txt",
  rights_framework: "lgpd",
  lens_priorities: ["privacy", "disputes"],
  updated_at: "2026-12-23T10:00:00Z",
};

const defaultPreferences: ReportPreferences = {
  default_format: "pdf",
  rights_framework: null,
  lens_priorities: ["privacy", "money", "disputes", "ownership", "exit"],
  updated_at: null,
};

describe("PreferencesPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.getReportPreferences).mockResolvedValue(defaultPreferences);
    vi.mocked(api.updateReportPreferences).mockImplementation(async (preferences) => ({
      ...preferences,
      updated_at: "2026-12-23T12:00:00Z",
    }));
  });

  it("loads saved preferences into the form", async () => {
    vi.mocked(api.getReportPreferences).mockResolvedValue(savedPreferences);

    render(<PreferencesPage />);

    const format = (await screen.findByLabelText("Default export format")) as HTMLSelectElement;
    expect(format.value).toBe("txt");
    expect((screen.getByLabelText("Default rights framework") as HTMLSelectElement).value).toBe(
      "lgpd"
    );
    expect(screen.getByRole("button", { name: "Privacy & data" })).toHaveAttribute(
      "aria-pressed",
      "true"
    );
    expect(screen.getByRole("button", { name: "Disputes & liability" })).toHaveAttribute(
      "aria-pressed",
      "true"
    );
    expect(screen.getByRole("button", { name: "Money & renewal" })).toHaveAttribute(
      "aria-pressed",
      "false"
    );
    expect(screen.getByText(/Last saved/i)).toBeInTheDocument();
  });

  it("saves the selected format, framework, and priorities", async () => {
    render(<PreferencesPage />);

    const format = (await screen.findByLabelText("Default export format")) as HTMLSelectElement;
    fireEvent.change(format, { target: { value: "json" } });
    fireEvent.change(screen.getByLabelText("Default rights framework"), {
      target: { value: "pipeda" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Content & ownership" }));
    fireEvent.click(screen.getByRole("button", { name: "Exit & changes" }));
    fireEvent.click(screen.getByRole("button", { name: /save preferences/i }));

    await waitFor(() => {
      expect(api.updateReportPreferences).toHaveBeenCalledWith({
        default_format: "json",
        rights_framework: "pipeda",
        lens_priorities: ["privacy", "money", "disputes"],
      });
    });
    await waitFor(() => {
      expect(toast.success).toHaveBeenCalledWith("Report preferences saved");
    });
    expect(screen.getByText(/Last saved/i)).toBeInTheDocument();
  });

  it("keeps at least one default priority selected", async () => {
    render(<PreferencesPage />);

    await screen.findByLabelText("Default export format");
    for (const label of [
      "Money & renewal",
      "Disputes & liability",
      "Content & ownership",
      "Exit & changes",
    ]) {
      fireEvent.click(screen.getByRole("button", { name: label }));
    }

    const last = screen.getByRole("button", { name: "Privacy & data" });
    expect(last).toBeDisabled();
    expect(last).toHaveAttribute("aria-pressed", "true");

    fireEvent.click(screen.getByRole("button", { name: /save preferences/i }));
    await waitFor(() => {
      expect(api.updateReportPreferences).toHaveBeenCalledWith({
        default_format: "pdf",
        rights_framework: null,
        lens_priorities: ["privacy"],
      });
    });
  });

  it("shows a retry state when loading fails", async () => {
    vi.mocked(api.getReportPreferences)
      .mockRejectedValueOnce(new Error("Could not load preferences"))
      .mockResolvedValueOnce(defaultPreferences);

    render(<PreferencesPage />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Could not load preferences");
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findByLabelText("Default export format")).toBeInTheDocument();
  });

  it("keeps the form available when saving fails", async () => {
    vi.mocked(api.updateReportPreferences).mockRejectedValueOnce(new Error("Save failed"));

    render(<PreferencesPage />);

    await screen.findByLabelText("Default export format");
    fireEvent.click(screen.getByRole("button", { name: /save preferences/i }));

    await waitFor(() => {
      expect(toast.error).toHaveBeenCalledWith("Save failed");
    });
    expect(screen.getByLabelText("Default export format")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /save preferences/i })).toBeEnabled();
  });
});
