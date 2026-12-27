import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { DecisionBrief } from "@/components/brief/DecisionBrief";
import { api } from "@/services/api";
import type { DecisionBrief as Brief, PriorityLens, ReportPreferences } from "@/types";

const defaultPreferences: ReportPreferences = {
  default_format: "pdf",
  rights_framework: null,
  lens_priorities: ["privacy", "money", "disputes", "ownership", "exit"],
  updated_at: null,
};

const lens: PriorityLens = {
  analysis_id: 7,
  selected: ["privacy", "money", "disputes", "ownership", "exit"],
  priorities: [
    {
      id: "privacy",
      label: "Privacy & data",
      description: "What is collected and who receives it.",
      score: 89,
      grade: "A",
      verdict: "Broadly balanced terms",
      status: "clear",
      status_label: "Clear",
      clause_count: 1,
      categories_found: ["data_collection"],
      top_clause: {
        clause_id: 11,
        category: "data_collection",
        label: "Data collection",
        risk_level: "HIGH",
        quote: "We collect your name and email.",
      },
    },
    {
      id: "money",
      label: "Money & renewal",
      description: "Prices, billing, and renewal.",
      score: 99,
      grade: "A",
      verdict: "Broadly balanced terms",
      status: "clear",
      status_label: "Clear",
      clause_count: 0,
      categories_found: [],
      top_clause: null,
    },
    {
      id: "disputes",
      label: "Disputes & liability",
      description: "Arbitration and liability caps.",
      score: 58,
      grade: "C",
      verdict: "Review the key clauses before accepting",
      status: "watch",
      status_label: "Watch",
      clause_count: 2,
      categories_found: ["arbitration", "liability_limitations"],
      top_clause: {
        clause_id: 11,
        category: "arbitration",
        label: "Arbitration",
        risk_level: "HIGH",
        quote: "You agree to binding arbitration.",
      },
    },
    {
      id: "ownership",
      label: "Content & ownership",
      description: "Ownership and licence.",
      score: 100,
      grade: "A",
      verdict: "Broadly balanced terms",
      status: "clear",
      status_label: "Clear",
      clause_count: 0,
      categories_found: [],
      top_clause: null,
    },
    {
      id: "exit",
      label: "Exit & changes",
      description: "Termination and changes.",
      score: 100,
      grade: "A",
      verdict: "Broadly balanced terms",
      status: "clear",
      status_label: "Clear",
      clause_count: 0,
      categories_found: [],
      top_clause: null,
    },
  ],
  overall: { score: 89, grade: "A", verdict: "Broadly balanced terms" },
  weakest: "disputes",
  strongest: "money",
  headline: "Disputes & liability is your weakest area at 58/100.",
  summary: "A second view of the same clause evidence.",
  disclaimer: "Informational only.",
};

const brief: Brief = {
  analysis_id: 7,
  document: {
    id: 3,
    filename: "Example Terms",
    source_type: "url",
    source_url: "https://example.com/terms",
    uploaded_at: "2026-12-01T00:00:00Z",
  },
  generated_at: "2026-12-13T00:00:00Z",
  score: 54,
  grade: "C",
  verdict: "Review the key clauses before accepting",
  headline: "2 high-risk clauses need attention.",
  risk_distribution: { LOW: 1, MEDIUM: 2, HIGH: 1, CRITICAL: 1 },
  document_date: { label: "Last updated", value: "December 1, 2026" },
  top_concerns: [
    {
      clause_id: 11,
      category: "arbitration",
      label: "Arbitration",
      risk_level: "HIGH",
      quote: "You agree to binding arbitration.",
      plain_english: "Disputes go to a private arbitrator.",
      why_it_matters: "You may give up your right to court.",
      recommended_action: "Check the opt-out window.",
      source_location: "Paragraph 3",
      confidence: 0.9,
    },
  ],
  actions: [
    {
      id: "action-arbitration",
      priority: "now",
      title: "Check the arbitration opt-out window",
      detail: "Send a written opt-out before the deadline.",
      clause_ids: [11],
      deadline: {
        label: "Arbitration opt-out window",
        value: "30 days",
        days: 30,
        context: "within 30 days of accepting these terms",
        clause_id: 11,
        category: "arbitration",
        confidence: 0.8,
      },
    },
  ],
  deadlines: [
    {
      label: "Arbitration opt-out window",
      value: "30 days",
      days: 30,
      context: "within 30 days of accepting these terms",
      clause_id: 11,
      category: "arbitration",
      confidence: 0.8,
    },
  ],
  money_terms: [
    {
      value: "$9.99",
      context: "monthly subscription fee",
      clause_id: 12,
      category: "payment_terms",
    },
  ],
  rights: {
    frameworks: ["gdpr"],
    items: [
      {
        right: "Access a copy of your personal data",
        basis: "Document references access rights",
        clause_category: "user_rights",
      },
    ],
    notes: "Eligibility depends on your location.",
  },
  contact: {
    company: "Example",
    website: "https://example.com/terms",
    emails: ["privacy@example.com"],
    address: null,
  },
  compound_risks: [
    {
      id: "no_effective_remedy",
      title: "No practical path to challenge a charge",
      severity: "CRITICAL",
      summary: "Dispute terms steer claims away from court while a liability cap limits recovery.",
      why_it_matters: "Together they can leave you without a realistic way to recover money.",
      recommended_action: "Check the arbitration opt-out window before you pay.",
      categories: ["arbitration", "liability_limitations"],
      clauses: [
        {
          clause_id: 11,
          category: "arbitration",
          label: "Arbitration",
          risk_level: "HIGH",
          quote: "You agree to binding arbitration.",
        },
      ],
    },
  ],
  questions_to_ask: ["Can I opt out of arbitration?"],
  positives: ["A retention period is disclosed."],
  stats: {
    total_clauses: 5,
    high_or_critical: 2,
    categories_detected: 4,
    categories_available: 21,
  },
  disclaimer: "Informational explanations only. Not legal advice.",
};

describe("DecisionBrief", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.spyOn(api, "getLens").mockResolvedValue(lens);
    vi.spyOn(api, "getReportPreferences").mockResolvedValue(defaultPreferences);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders the verdict, concerns, and action plan", async () => {
    render(
      <MemoryRouter>
        <DecisionBrief brief={brief} editable />
      </MemoryRouter>
    );

    expect(screen.getByText("Review the key clauses before accepting")).toBeInTheDocument();
    expect(screen.getByText("2 high-risk clauses need attention.")).toBeInTheDocument();
    expect(screen.getAllByText("Arbitration").length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText("Check the arbitration opt-out window")).toBeInTheDocument();
    expect(screen.getByText("$9.99")).toBeInTheDocument();
    expect(screen.getByText("Access a copy of your personal data")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /generate a rights request/i })).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /ask the company to change these terms/i })
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /add to calendar/i })).toBeInTheDocument();
    expect(screen.getByText("privacy@example.com")).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: /view clause/i }).length).toBeGreaterThanOrEqual(2);

    // Compound risks cite the clauses that triggered them.
    expect(screen.getByText("Risks that compound")).toBeInTheDocument();
    expect(screen.getByText("No practical path to challenge a charge")).toBeInTheDocument();
    expect(screen.getByText("Clauses that triggered this")).toBeInTheDocument();

    // Priority lens and Terms Receipt are available on the owner's brief.
    expect(screen.getByText("Priority lens")).toBeInTheDocument();
    expect(await screen.findByText("Disputes & liability is your weakest area at 58/100.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /download receipt/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /verify a receipt/i })).toBeInTheDocument();
  });

  it("offers all four rights frameworks and defaults to the detected one", async () => {
    render(
      <MemoryRouter>
        <DecisionBrief
          brief={{ ...brief, rights: { ...brief.rights, frameworks: ["lgpd"] } }}
          editable
        />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole("button", { name: /generate a rights request/i }));
    const select = screen.getByLabelText("Framework") as HTMLSelectElement;
    expect(Array.from(select.options).map((option) => option.textContent)).toEqual([
      "GDPR (EU / UK)",
      "CCPA / CPRA (California)",
      "LGPD (Brazil)",
      "PIPEDA (Canada)",
    ]);
    expect(select.value).toBe("lgpd");
    await screen.findByText("Disputes & liability is your weakest area at 58/100.");
  });

  it("applies saved report preferences to the rights framework and priority lens", async () => {
    const lensSpy = vi.mocked(api.getLens);
    vi.mocked(api.getReportPreferences).mockResolvedValue({
      default_format: "txt",
      rights_framework: "pipeda",
      lens_priorities: ["privacy", "money"],
      updated_at: "2026-12-23T00:00:00Z",
    });

    render(
      <MemoryRouter>
        <DecisionBrief brief={brief} editable />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(lensSpy).toHaveBeenLastCalledWith(7, ["privacy", "money"]);
    });
    const privacy = screen.getByRole("button", { name: "Privacy & data" });
    const disputes = screen.getByRole("button", { name: "Disputes & liability" });
    expect(privacy).toHaveAttribute("aria-pressed", "true");
    expect(disputes).toHaveAttribute("aria-pressed", "false");

    fireEvent.click(screen.getByRole("button", { name: /generate a rights request/i }));
    const framework = screen.getByLabelText("Framework") as HTMLSelectElement;
    expect(framework.value).toBe("pipeda");
  });

  it("never loads saved preferences in a read-only shared brief", async () => {
    render(
      <MemoryRouter>
        <DecisionBrief brief={brief} editable={false} />
      </MemoryRouter>
    );

    expect(api.getReportPreferences).not.toHaveBeenCalled();
  });

  it("persists checked actions on the device", async () => {
    render(
      <MemoryRouter>
        <DecisionBrief brief={brief} editable />
      </MemoryRouter>
    );

    await screen.findByText("Disputes & liability is your weakest area at 58/100.");
    const toggle = screen.getByRole("button", {
      name: /mark check the arbitration opt-out window as done/i,
    });
    fireEvent.click(toggle);

    expect(localStorage.getItem("clauseclear.actions.7")).toBe(
      JSON.stringify(["action-arbitration"])
    );
  });

  it("hides owner-only actions in a shared read-only brief", () => {
    render(
      <MemoryRouter>
        <DecisionBrief brief={brief} editable={false} />
      </MemoryRouter>
    );

    expect(screen.queryByRole("link", { name: /view clause/i })).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /generate a rights request/i })
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /ask the company to change these terms/i })
    ).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /add to calendar/i })).not.toBeInTheDocument();
    expect(screen.queryByText("privacy@example.com")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /share this brief/i })).not.toBeInTheDocument();
    expect(screen.queryByText("Priority lens")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /download receipt/i })).not.toBeInTheDocument();
    expect(screen.getByText("Risks that compound")).toBeInTheDocument();
    expect(screen.getByText("Informational explanations only. Not legal advice.")).toBeInTheDocument();
  });
});
