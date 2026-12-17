import { describe, it, expect, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { DecisionBrief } from "@/components/brief/DecisionBrief";
import type { DecisionBrief as Brief } from "@/types";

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
  });

  it("renders the verdict, concerns, and action plan", () => {
    render(
      <MemoryRouter>
        <DecisionBrief brief={brief} editable />
      </MemoryRouter>
    );

    expect(screen.getByText("Review the key clauses before accepting")).toBeInTheDocument();
    expect(screen.getByText("2 high-risk clauses need attention.")).toBeInTheDocument();
    expect(screen.getByText("Arbitration")).toBeInTheDocument();
    expect(screen.getByText("Check the arbitration opt-out window")).toBeInTheDocument();
    expect(screen.getByText("$9.99")).toBeInTheDocument();
    expect(screen.getByText("Access a copy of your personal data")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /generate a rights request/i })).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /ask the company to change these terms/i })
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /add to calendar/i })).toBeInTheDocument();
    expect(screen.getByText("privacy@example.com")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /view clause/i })).toBeInTheDocument();
  });

  it("persists checked actions on the device", () => {
    render(
      <MemoryRouter>
        <DecisionBrief brief={brief} editable />
      </MemoryRouter>
    );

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
    expect(screen.getByText("Informational explanations only. Not legal advice.")).toBeInTheDocument();
  });
});
