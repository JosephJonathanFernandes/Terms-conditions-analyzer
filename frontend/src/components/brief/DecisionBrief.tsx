import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  BadgeCheck,
  CalendarClock,
  CalendarPlus,
  CheckCircle2,
  Circle,
  Copy,
  Download,
  ExternalLink,
  FileText,
  HelpCircle,
  Layers,
  Mail,
  PenLine,
  Scale,
  ShieldCheck,
  Wallet,
} from "lucide-react";
import type { DecisionBrief as Brief, ReportPreferences, RightsFramework } from "@/types";
import { riskColor } from "@/utils/format";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { toast } from "@/components/ui/toast";
import { api } from "@/services/api";
import { PriorityLensPanel } from "@/components/brief/PriorityLensPanel";

interface Props {
  brief: Brief;
  editable?: boolean;
  shareUrl?: string | null;
  onShare?: () => void;
}

const PRIORITY_STYLES: Record<string, string> = {
  now: "bg-red-50 text-red-700 border-red-200",
  soon: "bg-amber-50 text-amber-700 border-amber-200",
  good_to_know: "bg-gray-50 text-gray-600 border-gray-200",
};

const PRIORITY_LABELS: Record<string, string> = {
  now: "Act now",
  soon: "Worth doing",
  good_to_know: "Good to know",
};

const RIGHTS_FRAMEWORKS: Array<{ value: RightsFramework; label: string }> = [
  { value: "gdpr", label: "GDPR (EU / UK)" },
  { value: "ccpa", label: "CCPA / CPRA (California)" },
  { value: "lgpd", label: "LGPD (Brazil)" },
  { value: "pipeda", label: "PIPEDA (Canada)" },
];

function defaultRightsFramework(frameworks: string[]): RightsFramework {
  return RIGHTS_FRAMEWORKS.find(({ value }) => frameworks.includes(value))?.value ?? "gdpr";
}

export function DecisionBrief({ brief, editable = false, shareUrl, onShare }: Props) {
  const storageKey = `clauseclear.actions.${brief.analysis_id}`;
  const [completed, setCompleted] = useState<string[]>(() => {
    try {
      const raw = localStorage.getItem(storageKey);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  });
  const [letterMode, setLetterMode] = useState<"rights" | "negotiation" | null>(null);
  const [letterFramework, setLetterFramework] = useState<RightsFramework>(() =>
    defaultRightsFramework(brief.rights.frameworks)
  );
  const frameworkChosen = useRef(false);
  const [preferences, setPreferences] = useState<ReportPreferences | null>(null);
  const [letterName, setLetterName] = useState("");
  const [letterEmail, setLetterEmail] = useState("");
  const [letterCompany, setLetterCompany] = useState("");
  const [downloading, setDownloading] = useState(false);
  const [downloadingCalendar, setDownloadingCalendar] = useState(false);
  const [downloadingReceipt, setDownloadingReceipt] = useState(false);
  const compoundRisks = brief.compound_risks ?? [];
  const savedPriorities = preferences?.lens_priorities;
  const savedLensPriorities =
    savedPriorities && savedPriorities.length > 0 && savedPriorities.length < 5
      ? savedPriorities
      : undefined;

  useEffect(() => {
    if (!editable) return;
    let cancelled = false;
    api
      .getReportPreferences()
      .then((saved) => {
        if (cancelled) return;
        setPreferences(saved);
        if (saved.rights_framework && !frameworkChosen.current) {
          setLetterFramework(saved.rights_framework);
        }
      })
      .catch(() => {
        // Preferences are optional; keep the detected framework and all priorities.
      });
    return () => {
      cancelled = true;
    };
  }, [editable]);

  const gradeTone = useMemo(() => gradeColor(brief.grade), [brief.grade]);
  const done = new Set(completed);

  const toggleAction = (id: string) => {
    const next = done.has(id) ? completed.filter((item) => item !== id) : [...completed, id];
    setCompleted(next);
    try {
      localStorage.setItem(storageKey, JSON.stringify(next));
    } catch {
      // Storage may be unavailable; checklist still works for this session.
    }
  };

  const copyQuestions = async () => {
    const text = brief.questions_to_ask.map((q) => `• ${q}`).join("\n");
    try {
      await navigator.clipboard.writeText(text);
      toast.success("Questions copied");
    } catch {
      toast.error("Could not copy to clipboard");
    }
  };

  const copySummary = async () => {
    const text = [
      `${brief.document.filename} — Grade ${brief.grade} (${brief.score}/100)`,
      brief.verdict,
      "",
      ...brief.top_concerns.map(
        (c) => `• [${c.risk_level}] ${c.label}: ${c.why_it_matters}`
      ),
      ...(compoundRisks.length > 0
        ? [
            "",
            "Compound risks:",
            ...compoundRisks.map((risk) => `• [${risk.severity}] ${risk.title}: ${risk.summary}`),
          ]
        : []),
      "",
      "Action plan:",
      ...brief.actions.map((a) => `- ${a.title}: ${a.detail}`),
    ].join("\n");
    try {
      await navigator.clipboard.writeText(text);
      toast.success("Summary copied");
    } catch {
      toast.error("Could not copy to clipboard");
    }
  };

  const downloadLetter = async () => {
    if (!letterMode) return;
    setDownloading(true);
    try {
      const details = {
        name: letterName || undefined,
        email: letterEmail || undefined,
        company: letterCompany || undefined,
      };
      const res =
        letterMode === "negotiation"
          ? await api.downloadNegotiationLetter(brief.analysis_id, details)
          : await api.downloadRightsLetter(brief.analysis_id, letterFramework, details);
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download =
        letterMode === "negotiation"
          ? `clauseclear-negotiation-request-${brief.analysis_id}.txt`
          : `clauseclear-${letterFramework}-request-${brief.analysis_id}.txt`;
      document.body.appendChild(anchor);
      anchor.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(anchor);
      toast.success(
        letterMode === "negotiation"
          ? "Change request downloaded — review before sending"
          : "Rights request downloaded — review before sending"
      );
      setLetterMode(null);
    } catch (err: any) {
      toast.error(err.message || "Could not generate the letter");
    } finally {
      setDownloading(false);
    }
  };

  const downloadCalendar = async () => {
    setDownloadingCalendar(true);
    try {
      const res = await api.downloadDeadlines(brief.analysis_id);
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `clauseclear-deadlines-${brief.analysis_id}.ics`;
      document.body.appendChild(anchor);
      anchor.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(anchor);
      toast.success("Calendar downloaded — import it into your calendar app");
    } catch (err: any) {
      toast.error(err.message || "Could not export the calendar");
    } finally {
      setDownloadingCalendar(false);
    }
  };

  const downloadReceipt = async () => {
    setDownloadingReceipt(true);
    try {
      const res = await api.downloadReceipt(brief.analysis_id);
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `clauseclear-receipt-${brief.analysis_id}.json`;
      document.body.appendChild(anchor);
      anchor.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(anchor);
      toast.success("Receipt downloaded — anyone can verify it later");
    } catch (err: any) {
      toast.error(err.message || "Could not generate the receipt");
    } finally {
      setDownloadingReceipt(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Verdict */}
      <section className={`rounded-2xl border p-6 shadow-sm ${gradeTone.surface}`}>
        <div className="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
          <div className="flex items-start gap-4">
            <div className={`flex h-20 w-20 shrink-0 flex-col items-center justify-center rounded-2xl border-2 bg-white ${gradeTone.border}`}>
              <span className={`text-3xl font-black leading-none ${gradeTone.text}`}>{brief.grade}</span>
              <span className="mt-1 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                {brief.score}/100
              </span>
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-gray-500">Decision Brief</p>
              <h2 className="mt-1 text-2xl font-bold text-navy-900">{brief.verdict}</h2>
              <p className="mt-2 max-w-2xl text-sm text-gray-700">{brief.headline}</p>
              <p className="mt-2 text-xs text-gray-500">
                {brief.document.filename}
                {brief.document.source_url ? ` • ${brief.document.source_url}` : ""}
                {brief.document_date ? ` • ${brief.document_date.label}: ${brief.document_date.value}` : ""}
              </p>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 md:grid-cols-2">
            <MiniStat label="Clauses" value={brief.stats.total_clauses} />
            <MiniStat label="High risk" value={brief.stats.high_or_critical} tone="text-red-600" />
            <MiniStat label="Deadlines" value={brief.deadlines.length} tone="text-amber-600" />
            <MiniStat label="Data rights" value={brief.rights.items.length} tone="text-blue-600" />
          </div>
        </div>

        <div className="mt-5 flex flex-wrap gap-2">
          <Button variant="outline" size="sm" onClick={copySummary}>
            <Copy className="mr-1.5 h-4 w-4" /> Copy summary
          </Button>
          {editable && (
            <Link
              to={`/qa/${brief.analysis_id}`}
              className="inline-flex h-9 items-center rounded-md border border-gray-300 bg-white px-3 text-sm font-medium hover:bg-gray-50"
            >
              <HelpCircle className="mr-1.5 h-4 w-4" /> Ask about a clause
            </Link>
          )}
          {editable && onShare && (
            <Button variant="outline" size="sm" onClick={onShare}>
              <ExternalLink className="mr-1.5 h-4 w-4" /> Share this brief
            </Button>
          )}
          {shareUrl && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                navigator.clipboard.writeText(shareUrl);
                toast.success("Share link copied");
              }}
            >
              <Copy className="mr-1.5 h-4 w-4" /> Copy share link
            </Button>
          )}
        </div>
      </section>

      {/* Top concerns */}
      {brief.top_concerns.length > 0 && (
        <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <div className="mb-4 flex items-center gap-2">
            <AlertTriangle className="h-5 w-5 text-orange-600" />
            <h3 className="text-lg font-bold text-navy-900">What matters most</h3>
            <span className="text-sm text-gray-500">Ranked by risk and legal impact</span>
          </div>
          <div className="space-y-4">
            {brief.top_concerns.map((concern) => (
              <article key={`${concern.clause_id}-${concern.category}`} className="rounded-xl border border-gray-200 p-4">
                <div className="flex flex-wrap items-center gap-2">
                  <span className={`rounded border px-2 py-0.5 text-xs font-semibold ${riskColor(concern.risk_level)}`}>
                    {concern.risk_level}
                  </span>
                  <h4 className="text-sm font-bold text-navy-900">{concern.label}</h4>
                  {concern.source_location && (
                    <span className="text-xs text-gray-400">{concern.source_location}</span>
                  )}
                  {editable && (
                    <Link
                      to={`/clause/${concern.clause_id}`}
                      className="ml-auto text-xs font-medium text-blue-600 hover:underline"
                    >
                      View clause →
                    </Link>
                  )}
                </div>
                <blockquote className="mt-3 border-l-2 border-gray-300 pl-3 text-sm italic text-gray-600">
                  “{concern.quote}”
                </blockquote>
                <div className="mt-3 grid gap-2 md:grid-cols-2">
                  <p className="text-sm text-gray-700">
                    <span className="font-semibold text-navy-900">Why it matters: </span>
                    {concern.why_it_matters}
                  </p>
                  <p className="text-sm text-gray-700">
                    <span className="font-semibold text-navy-900">What to do: </span>
                    {concern.recommended_action}
                  </p>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {/* Compound risks */}
      {compoundRisks.length > 0 && (
        <section className="rounded-xl border border-orange-200 bg-orange-50/30 p-6 shadow-sm">
          <div className="mb-1 flex items-center gap-2">
            <Layers className="h-5 w-5 text-orange-600" />
            <h3 className="text-lg font-bold text-navy-900">Risks that compound</h3>
          </div>
          <p className="mb-4 text-sm text-gray-600">
            Each clause can look manageable on its own. These flags fire when clauses read together
            create a bigger problem — every flag cites the clauses that triggered it.
          </p>
          <div className="space-y-4">
            {compoundRisks.map((risk) => (
              <article key={risk.id} className="rounded-xl border border-orange-100 bg-white p-4">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`rounded border px-2 py-0.5 text-xs font-semibold ${riskColor(risk.severity)}`}
                  >
                    {risk.severity}
                  </span>
                  <h4 className="text-sm font-bold text-navy-900">{risk.title}</h4>
                </div>
                <p className="mt-2 text-sm text-gray-700">{risk.summary}</p>
                <div className="mt-3 grid gap-2 md:grid-cols-2">
                  <p className="text-sm text-gray-700">
                    <span className="font-semibold text-navy-900">Why it matters: </span>
                    {risk.why_it_matters}
                  </p>
                  <p className="text-sm text-gray-700">
                    <span className="font-semibold text-navy-900">What to do: </span>
                    {risk.recommended_action}
                  </p>
                </div>
                <div className="mt-3 space-y-2">
                  <p className="text-xs font-semibold uppercase tracking-wider text-gray-500">
                    Clauses that triggered this
                  </p>
                  {risk.clauses.map((clause) => (
                    <div
                      key={`${risk.id}-${clause.clause_id}`}
                      className="rounded-lg border border-gray-200 bg-gray-50/60 p-3"
                    >
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${riskColor(
                            clause.risk_level
                          )}`}
                        >
                          {clause.risk_level}
                        </span>
                        <span className="text-xs font-semibold text-gray-700">{clause.label}</span>
                        {editable && (
                          <Link
                            to={`/clause/${clause.clause_id}`}
                            className="ml-auto text-[11px] font-medium text-blue-600 hover:underline"
                          >
                            View clause →
                          </Link>
                        )}
                      </div>
                      <blockquote className="mt-1.5 border-l-2 border-gray-300 pl-2 text-xs italic text-gray-600">
                        “{clause.quote}”
                      </blockquote>
                    </div>
                  ))}
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {/* Priority lens */}
      {editable && (
        <PriorityLensPanel
          key={savedLensPriorities ? `saved-${savedLensPriorities.join("-")}` : "all"}
          analysisId={brief.analysis_id}
          editable={editable}
          defaultPriorities={savedLensPriorities}
        />
      )}

      {/* Action plan */}
      <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
        <div className="mb-1 flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-blue-600" />
          <h3 className="text-lg font-bold text-navy-900">Your action plan</h3>
        </div>
        <p className="mb-4 text-sm text-gray-500">
          Check items off as you handle them. Progress is saved on this device.
        </p>
        <div className="space-y-2">
          {brief.actions.map((action) => {
            const isDone = done.has(action.id);
            return (
              <div
                key={action.id}
                className={`flex items-start gap-3 rounded-lg border p-3 transition-colors ${isDone ? "border-green-200 bg-green-50/60" : "border-gray-200"}`}
              >
                <button
                  type="button"
                  onClick={() => toggleAction(action.id)}
                  className="mt-0.5 shrink-0 text-gray-400 hover:text-blue-600"
                  aria-label={isDone ? `Mark ${action.title} as not done` : `Mark ${action.title} as done`}
                >
                  {isDone ? <CheckCircle2 className="h-5 w-5 text-green-600" /> : <Circle className="h-5 w-5" />}
                </button>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold ${PRIORITY_STYLES[action.priority] || PRIORITY_STYLES.soon}`}>
                      {PRIORITY_LABELS[action.priority] || action.priority}
                    </span>
                    <h4 className={`text-sm font-semibold ${isDone ? "text-gray-500 line-through" : "text-navy-900"}`}>
                      {action.title}
                    </h4>
                  </div>
                  <p className="mt-1 text-sm text-gray-600">{action.detail}</p>
                  {action.deadline && (
                    <p className="mt-1 text-xs text-amber-700">
                      <CalendarClock className="mr-1 inline h-3.5 w-3.5" />
                      {action.deadline.label}: {action.deadline.value} — {action.deadline.context}
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Deadlines + money */}
      {(brief.deadlines.length > 0 || brief.money_terms.length > 0) && (
        <div className="grid gap-6 md:grid-cols-2">
          {brief.deadlines.length > 0 && (
            <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <CalendarClock className="h-5 w-5 text-amber-600" />
                  <h3 className="text-lg font-bold text-navy-900">Dates and deadlines</h3>
                </div>
                {editable && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={downloadCalendar}
                    disabled={downloadingCalendar}
                  >
                    <CalendarPlus className="mr-1.5 h-4 w-4" />
                    {downloadingCalendar ? "Exporting…" : "Add to calendar"}
                  </Button>
                )}
              </div>
              <div className="space-y-3">
                {brief.deadlines.map((deadline, index) => (
                  <div key={`${deadline.label}-${deadline.value}-${index}`} className="rounded-lg border border-amber-100 bg-amber-50/50 p-3">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-navy-900">{deadline.label}</span>
                      <span className="rounded-full bg-white px-2 py-0.5 text-xs font-bold text-amber-700">
                        {deadline.value}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-gray-600">{deadline.context}</p>
                  </div>
                ))}
              </div>
            </section>
          )}
          {brief.money_terms.length > 0 && (
            <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
              <div className="mb-4 flex items-center gap-2">
                <Wallet className="h-5 w-5 text-green-600" />
                <h3 className="text-lg font-bold text-navy-900">Money terms</h3>
              </div>
              <div className="space-y-3">
                {brief.money_terms.map((term, index) => (
                  <div key={`${term.value}-${index}`} className="rounded-lg border border-gray-200 p-3">
                    <p className="text-sm font-bold text-navy-900">{term.value}</p>
                    <p className="mt-1 text-xs text-gray-600">{term.context}</p>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      {/* Questions */}
      {brief.questions_to_ask.length > 0 && (
        <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <div className="mb-4 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <HelpCircle className="h-5 w-5 text-purple-600" />
              <h3 className="text-lg font-bold text-navy-900">Questions worth asking</h3>
            </div>
            <Button variant="outline" size="sm" onClick={copyQuestions}>
              <Copy className="mr-1.5 h-4 w-4" /> Copy all
            </Button>
          </div>
          <ul className="space-y-2">
            {brief.questions_to_ask.map((question) => (
              <li key={question} className="flex gap-2 text-sm text-gray-700">
                <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-purple-400" />
                {question}
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* Rights */}
      {(brief.rights.items.length > 0 || brief.rights.frameworks.length > 0) && (
        <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <div className="mb-4 flex items-center gap-2">
            <Scale className="h-5 w-5 text-blue-600" />
            <h3 className="text-lg font-bold text-navy-900">Your data rights</h3>
          </div>
          {brief.rights.frameworks.length > 0 && (
            <p className="mb-3 text-sm text-gray-600">
              This document references{" "}
              <span className="font-semibold uppercase">{brief.rights.frameworks.join(", ")}</span>.
              Eligibility depends on where you live.
            </p>
          )}
          <ul className="space-y-2">
            {brief.rights.items.map((item) => (
              <li key={item.right} className="rounded-lg border border-blue-100 bg-blue-50/40 p-3">
                <p className="text-sm font-semibold text-navy-900">{item.right}</p>
                <p className="text-xs text-gray-600">{item.basis}</p>
              </li>
            ))}
          </ul>
          {editable && (
            <div className="mt-4 flex flex-wrap gap-2">
              <Button size="sm" onClick={() => setLetterMode("rights")}>
                <FileText className="mr-1.5 h-4 w-4" /> Generate a rights request
              </Button>
              <Button variant="outline" size="sm" onClick={() => setLetterMode("negotiation")}>
                <PenLine className="mr-1.5 h-4 w-4" /> Ask the company to change these terms
              </Button>
              <span className="w-full text-xs text-gray-500">
                Both letters are pre-filled with the clauses found in this document.
              </span>
            </div>
          )}
        </section>
      )}

      {/* Contact */}
      {editable &&
        (brief.contact?.emails.length > 0 || brief.contact?.address || brief.contact?.company) && (
          <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
            <div className="mb-4 flex items-center gap-2">
              <Mail className="h-5 w-5 text-blue-600" />
              <h3 className="text-lg font-bold text-navy-900">Who to contact</h3>
            </div>
            <div className="grid gap-3 md:grid-cols-2">
              {brief.contact.company && (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-gray-500">Company</p>
                  <p className="mt-1 text-sm text-gray-800">{brief.contact.company}</p>
                </div>
              )}
              {brief.contact.emails.length > 0 && (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-gray-500">Email</p>
                  <div className="mt-1 flex flex-wrap gap-2">
                    {brief.contact.emails.map((email) => (
                      <a
                        key={email}
                        href={`mailto:${email}`}
                        className="text-sm text-blue-600 hover:underline"
                      >
                        {email}
                      </a>
                    ))}
                  </div>
                </div>
              )}
              {brief.contact.address && (
                <div className="md:col-span-2">
                  <p className="text-xs font-semibold uppercase tracking-wider text-gray-500">Postal address</p>
                  <p className="mt-1 text-sm text-gray-800">{brief.contact.address}</p>
                </div>
              )}
            </div>
            <p className="mt-3 text-xs text-gray-500">
              Detected from the document text. Verify the details before sending a request.
            </p>
          </section>
        )}

      {/* Positives */}
      {brief.positives.length > 0 && (
        <section className="rounded-xl border border-green-200 bg-green-50/40 p-6">
          <div className="mb-3 flex items-center gap-2">
            <CheckCircle2 className="h-5 w-5 text-green-600" />
            <h3 className="text-lg font-bold text-navy-900">What looks reasonable</h3>
          </div>
          <ul className="space-y-2">
            {brief.positives.map((positive) => (
              <li key={positive} className="flex gap-2 text-sm text-gray-700">
                <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-green-500" />
                {positive}
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* Terms Receipt */}
      {editable && (
        <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <div className="mb-1 flex items-center gap-2">
            <BadgeCheck className="h-5 w-5 text-teal-600" />
            <h3 className="text-lg font-bold text-navy-900">Verifiable Terms Receipt</h3>
          </div>
          <p className="text-sm text-gray-600">
            A signed JSON snapshot of this analysis: the grade, score, cited categories, and a
            SHA-256 hash of the analyzed text. Save it and anyone can verify later that it was
            issued by this ClauseClear server and has not been edited.
          </p>
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <Button size="sm" onClick={downloadReceipt} disabled={downloadingReceipt}>
              <Download className="mr-1.5 h-4 w-4" />
              {downloadingReceipt ? "Generating…" : "Download receipt (JSON)"}
            </Button>
            <Link
              to="/verify"
              className="inline-flex h-9 items-center rounded-md border border-gray-300 bg-white px-3 text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              Verify a receipt
            </Link>
          </div>
        </section>
      )}

      <div className="rounded-lg bg-gray-100 p-4 text-xs text-gray-500">
        {brief.disclaimer}
      </div>

      <Dialog open={letterMode !== null} onOpenChange={(open) => !open && setLetterMode(null)}>
        <h3 className="text-lg font-bold text-navy-900">
          {letterMode === "negotiation"
            ? "Ask the company to change these terms"
            : "Generate a data rights request"}
        </h3>
        <p className="mt-1 text-sm text-gray-600">
          {letterMode === "negotiation"
            ? "This letter cites the clauses that matter most and asks for specific changes. Review it before sending."
            : "Choose the law that applies to you. The letter cites the clauses found in this document. Review it before sending."}
        </p>
        <div className="mt-4 space-y-3">
          {letterMode !== "negotiation" && (
            <div>
              <label htmlFor="rights-framework" className="mb-1 block text-sm font-medium text-gray-700">
                Framework
              </label>
              <select
                id="rights-framework"
                className="input"
                value={letterFramework}
                onChange={(e) => {
                  frameworkChosen.current = true;
                  setLetterFramework(e.target.value as RightsFramework);
                }}
              >
                {RIGHTS_FRAMEWORKS.map((framework) => (
                  <option key={framework.value} value={framework.value}>
                    {framework.label}
                  </option>
                ))}
              </select>
            </div>
          )}
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="rights-name" className="mb-1 block text-sm font-medium text-gray-700">
                Your name (optional)
              </label>
              <input id="rights-name" className="input" value={letterName} onChange={(e) => setLetterName(e.target.value)} placeholder="[Your full name]" />
            </div>
            <div>
              <label htmlFor="rights-email" className="mb-1 block text-sm font-medium text-gray-700">
                Your email (optional)
              </label>
              <input id="rights-email" className="input" type="email" value={letterEmail} onChange={(e) => setLetterEmail(e.target.value)} placeholder="[Your email address]" />
            </div>
          </div>
          <div>
            <label htmlFor="rights-company" className="mb-1 block text-sm font-medium text-gray-700">
              Company name (optional)
            </label>
            <input id="rights-company" className="input" value={letterCompany} onChange={(e) => setLetterCompany(e.target.value)} placeholder="Detected from the source URL" />
          </div>
        </div>
        <div className="mt-5 flex justify-end gap-2">
          <Button variant="outline" onClick={() => setLetterMode(null)}>Cancel</Button>
          <Button onClick={downloadLetter} disabled={downloading}>
            <Download className="mr-1.5 h-4 w-4" />
            {downloading ? "Generating…" : "Download letter"}
          </Button>
        </div>
      </Dialog>
    </div>
  );
}

function MiniStat({ label, value, tone }: { label: string; value: number; tone?: string }) {
  return (
    <div className="rounded-lg border border-white/60 bg-white/70 p-3">
      <p className="text-[11px] font-medium uppercase tracking-wider text-gray-500">{label}</p>
      <p className={`text-xl font-bold ${tone || "text-navy-900"}`}>{value}</p>
    </div>
  );
}

function gradeColor(grade: string): { surface: string; border: string; text: string } {
  switch (grade) {
    case "A":
      return { surface: "border-green-200 bg-gradient-to-br from-green-50 to-white", border: "border-green-300", text: "text-green-700" };
    case "B":
      return { surface: "border-blue-200 bg-gradient-to-br from-blue-50 to-white", border: "border-blue-300", text: "text-blue-700" };
    case "C":
      return { surface: "border-amber-200 bg-gradient-to-br from-amber-50 to-white", border: "border-amber-300", text: "text-amber-700" };
    case "D":
      return { surface: "border-orange-200 bg-gradient-to-br from-orange-50 to-white", border: "border-orange-300", text: "text-orange-700" };
    default:
      return { surface: "border-red-200 bg-gradient-to-br from-red-50 to-white", border: "border-red-300", text: "text-red-700" };
  }
}
