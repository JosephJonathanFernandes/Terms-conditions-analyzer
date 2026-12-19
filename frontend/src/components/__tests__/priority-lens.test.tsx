import { describe, it, expect, afterEach, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { PriorityLensPanel } from "@/components/brief/PriorityLensPanel";
import { api } from "@/services/api";
import type { PriorityLens, LensPriorityResult } from "@/types";

function priority(
  id: LensPriorityResult["id"],
  label: string,
  score: number,
  status: PriorityLens["priorities"][number]["status"]
): LensPriorityResult {
  return {
    id,
    label,
    description: `${label} description`,
    score,
    grade: score >= 85 ? "A" : "C",
    verdict: score >= 85 ? "Broadly balanced terms" : "Review the key clauses before accepting",
    status,
    status_label: status === "clear" ? "Clear" : status === "watch" ? "Watch" : "Concern",
    clause_count: status === "clear" ? 0 : 1,
    categories_found: status === "clear" ? [] : ["arbitration"],
    top_clause:
      status === "clear"
        ? null
        : {
            clause_id: 11,
            category: "arbitration",
            label: "Arbitration",
            risk_level: "HIGH",
            quote: "You agree to binding arbitration.",
          },
  };
}

const allLens: PriorityLens = {
  analysis_id: 7,
  selected: ["privacy", "money", "disputes", "ownership", "exit"],
  priorities: [
    priority("privacy", "Privacy & data", 92, "clear"),
    priority("money", "Money & renewal", 88, "clear"),
    priority("disputes", "Disputes & liability", 58, "watch"),
    priority("ownership", "Content & ownership", 100, "clear"),
    priority("exit", "Exit & changes", 95, "clear"),
  ],
  overall: { score: 87, grade: "A", verdict: "Broadly balanced terms" },
  weakest: "disputes",
  strongest: "ownership",
  headline: "Nothing urgent, but Disputes & liability is worth a closer look at 58/100.",
  summary: "A second view of the same clause evidence.",
  disclaimer: "The priority lens does not change the document's overall grade.",
};

const privacyOnly: PriorityLens = {
  ...allLens,
  selected: ["privacy"],
  priorities: [allLens.priorities[0]],
  weakest: "privacy",
  strongest: "privacy",
  headline: "No major concerns in the priorities you selected.",
};

describe("PriorityLensPanel", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("loads every priority by default and renders scores and the top clause", async () => {
    const spy = vi.spyOn(api, "getLens").mockResolvedValue(allLens);

    render(
      <MemoryRouter>
        <PriorityLensPanel analysisId={7} editable />
      </MemoryRouter>
    );

    expect(screen.getByText("Priority lens")).toBeInTheDocument();
    expect(
      await screen.findByText(
        "Nothing urgent, but Disputes & liability is worth a closer look at 58/100."
      )
    ).toBeInTheDocument();
    expect(spy).toHaveBeenCalledWith(7, ["privacy", "money", "disputes", "ownership", "exit"]);
    expect(screen.getByText("58")).toBeInTheDocument();
    expect(screen.getByText(/You agree to binding arbitration/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /view clause/i })).toHaveAttribute(
      "href",
      "/clause/11"
    );
    expect(
      screen.getByText("The priority lens does not change the document's overall grade.")
    ).toBeInTheDocument();
  });

  it("re-requests the lens when a priority is toggled off and keeps one selected", async () => {
    const spy = vi
      .spyOn(api, "getLens")
      .mockResolvedValueOnce(allLens)
      .mockResolvedValue(privacyOnly);

    render(
      <MemoryRouter>
        <PriorityLensPanel analysisId={7} editable={false} />
      </MemoryRouter>
    );

    await screen.findByText(allLens.headline);

    for (const label of ["Money & renewal", "Disputes & liability", "Content & ownership", "Exit & changes"]) {
      fireEvent.click(screen.getByRole("button", { name: label }));
    }

    await waitFor(() => {
      expect(spy).toHaveBeenLastCalledWith(7, ["privacy"]);
    });
    expect(
      await screen.findByText("No major concerns in the priorities you selected.")
    ).toBeInTheDocument();

    // The last selected priority cannot be toggled off.
    const last = screen.getByRole("button", { name: "Privacy & data" });
    expect(last).toBeDisabled();
    expect(last).toHaveAttribute("aria-pressed", "true");
    expect(spy).toHaveBeenCalledTimes(5);
  });

  it("shows an error when the lens cannot load", async () => {
    vi.spyOn(api, "getLens").mockRejectedValue(new Error("offline"));

    render(
      <MemoryRouter>
        <PriorityLensPanel analysisId={7} />
      </MemoryRouter>
    );

    expect(await screen.findByText("Could not load the priority lens.")).toBeInTheDocument();
  });
});
