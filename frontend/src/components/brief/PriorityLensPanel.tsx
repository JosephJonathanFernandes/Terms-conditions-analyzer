import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { SlidersHorizontal } from "lucide-react";
import type { LensPriority, PriorityLens } from "@/types";
import { api } from "@/services/api";
import { riskColor } from "@/utils/format";

const PRIORITY_OPTIONS: Array<{ id: LensPriority; label: string }> = [
  { id: "privacy", label: "Privacy & data" },
  { id: "money", label: "Money & renewal" },
  { id: "disputes", label: "Disputes & liability" },
  { id: "ownership", label: "Content & ownership" },
  { id: "exit", label: "Exit & changes" },
];

const ALL_PRIORITIES: LensPriority[] = PRIORITY_OPTIONS.map((option) => option.id);

function initialSelection(defaults?: LensPriority[]): LensPriority[] {
  const valid = ALL_PRIORITIES.filter((id) => defaults?.includes(id));
  return valid.length > 0 ? valid : [...ALL_PRIORITIES];
}

const STATUS_STYLES: Record<string, string> = {
  clear: "border-green-200 bg-green-50 text-green-700",
  watch: "border-amber-200 bg-amber-50 text-amber-700",
  concern: "border-red-200 bg-red-50 text-red-700",
};

interface Props {
  analysisId: number;
  editable?: boolean;
  defaultPriorities?: LensPriority[];
}

export function PriorityLensPanel({ analysisId, editable = false, defaultPriorities }: Props) {
  const [selected, setSelected] = useState<LensPriority[]>(() =>
    initialSelection(defaultPriorities)
  );
  const [lens, setLens] = useState<PriorityLens | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .getLens(analysisId, selected)
      .then((result) => {
        if (!cancelled) {
          setLens(result);
          setLoading(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setError("Could not load the priority lens.");
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [analysisId, selected]);

  const toggle = (id: LensPriority) => {
    setSelected((current) => {
      if (current.includes(id)) {
        if (current.length === 1) return current;
        return ALL_PRIORITIES.filter((item) => item !== id && current.includes(item));
      }
      return ALL_PRIORITIES.filter((item) => item === id || current.includes(item));
    });
    setLoading(true);
    setError(null);
  };

  return (
    <section
      aria-label="Priority lens"
      className="rounded-xl border border-indigo-200 bg-gradient-to-br from-indigo-50/50 to-white p-6 shadow-sm"
    >
      <div className="mb-1 flex items-center gap-2">
        <SlidersHorizontal className="h-5 w-5 text-indigo-600" />
        <h3 className="text-lg font-bold text-navy-900">Priority lens</h3>
      </div>
      <p className="text-sm text-gray-600">
        The overall grade treats every clause equally. Pick what matters to you and see the same
        clause evidence re-weighted — the document&apos;s overall grade does not change.
      </p>

      <div className="mt-4 flex flex-wrap gap-2" role="group" aria-label="Choose priorities">
        {PRIORITY_OPTIONS.map((option) => {
          const active = selected.includes(option.id);
          const onlyOne = active && selected.length === 1;
          return (
            <button
              key={option.id}
              type="button"
              aria-pressed={active}
              disabled={onlyOne}
              onClick={() => toggle(option.id)}
              className={`rounded-full border px-3 py-1 text-xs font-semibold transition-colors ${
                active
                  ? "border-indigo-300 bg-indigo-600 text-white"
                  : "border-gray-300 bg-white text-gray-600 hover:border-indigo-300 hover:text-indigo-700"
              } ${onlyOne ? "cursor-default opacity-90" : ""}`}
            >
              {option.label}
            </button>
          );
        })}
      </div>

      {loading && !lens && <p className="mt-4 text-sm text-gray-500">Scoring your priorities…</p>}
      {error && !lens && <p className="mt-4 text-sm text-red-600">{error}</p>}
      {lens && (
        <div className={`mt-5 transition-opacity ${loading ? "opacity-60" : "opacity-100"}`}>
          <div className="flex flex-wrap items-center gap-3 rounded-lg border border-indigo-100 bg-white p-4">
            <div className="flex h-12 w-12 shrink-0 flex-col items-center justify-center rounded-lg border border-indigo-200 bg-indigo-50">
              <span className="text-lg font-black leading-none text-indigo-700">
                {lens.overall.grade}
              </span>
              <span className="text-[10px] font-semibold text-gray-500">
                {lens.overall.score}/100
              </span>
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-navy-900">{lens.headline}</p>
              <p className="mt-0.5 text-xs text-gray-500">{lens.overall.verdict}</p>
            </div>
          </div>

          <div className="mt-3 grid gap-3 md:grid-cols-2">
            {lens.priorities.map((item) => (
              <article
                key={item.id}
                className="rounded-lg border border-gray-200 bg-white p-4"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <h4 className="text-sm font-bold text-navy-900">{item.label}</h4>
                  <span
                    className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold ${
                      STATUS_STYLES[item.status] || STATUS_STYLES.clear
                    }`}
                  >
                    {item.status_label}
                  </span>
                  <span className="ml-auto text-sm font-bold text-navy-900">
                    {item.score}
                    <span className="text-xs font-medium text-gray-400">/100 · {item.grade}</span>
                  </span>
                </div>
                <p className="mt-2 text-xs text-gray-600">{item.verdict}</p>
                <p className="mt-1 text-xs text-gray-500">
                  {item.clause_count === 0
                    ? "No clauses detected in this area."
                    : `${item.clause_count} clause${item.clause_count === 1 ? "" : "s"} detected in this area.`}
                </p>
                {item.top_clause && (
                  <div className="mt-3 rounded-md border border-gray-100 bg-gray-50 p-2.5">
                    <div className="flex items-center gap-2">
                      <span
                        className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${riskColor(
                          item.top_clause.risk_level
                        )}`}
                      >
                        {item.top_clause.risk_level}
                      </span>
                      <span className="text-xs font-semibold text-gray-700">
                        {item.top_clause.label}
                      </span>
                      {editable && item.top_clause.clause_id != null && (
                        <Link
                          to={`/clause/${item.top_clause.clause_id}`}
                          className="ml-auto text-[11px] font-medium text-blue-600 hover:underline"
                        >
                          View clause →
                        </Link>
                      )}
                    </div>
                    <blockquote className="mt-1.5 border-l-2 border-gray-300 pl-2 text-xs italic text-gray-600">
                      “{item.top_clause.quote}”
                    </blockquote>
                  </div>
                )}
              </article>
            ))}
          </div>
          <p className="mt-3 text-xs text-gray-500">{lens.disclaimer}</p>
        </div>
      )}
    </section>
  );
}
