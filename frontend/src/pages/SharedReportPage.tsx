import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowRight, ShieldCheck } from "lucide-react";
import { api } from "@/services/api";
import { DecisionBrief } from "@/components/brief/DecisionBrief";
import { Skeleton } from "@/components/ui/skeleton";
import { formatDate, riskColor } from "@/utils/format";
import type { SharedReport } from "@/types";

export function SharedReportPage() {
  const { token } = useParams<{ token: string }>();
  const [report, setReport] = useState<SharedReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (token) void load();
  }, [token]);

  const load = async () => {
    setLoading(true);
    try {
      setReport(await api.getSharedReport(token!));
    } catch (err: any) {
      setError(err.message || "This shared report is unavailable or has expired");
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto py-10 space-y-4">
        <Skeleton variant="block" className="h-40 w-full" />
        <Skeleton variant="block" className="h-64 w-full" />
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="max-w-xl mx-auto py-20 text-center">
        <ShieldCheck className="mx-auto mb-3 h-10 w-10 text-gray-400" />
        <h1 className="text-xl font-bold text-navy-900">Report unavailable</h1>
        <p className="mt-2 text-sm text-gray-600">{error}</p>
        <Link to="/" className="mt-6 inline-flex items-center text-sm font-medium text-blue-600 hover:underline">
          Analyze your own terms <ArrowRight className="ml-1 h-4 w-4" />
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-gray-200 bg-white p-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-gray-500">Shared read-only report</p>
          <h1 className="text-lg font-bold text-navy-900">
            {report.brief.document.filename}
          </h1>
          <p className="text-xs text-gray-500">
            Shared {formatDate(report.share.created_at)} • {report.share.view_count} view(s)
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <img
            src={api.shareBadgeUrl(report.share.token)}
            alt="ClauseClear grade badge"
            className="h-12 w-auto"
          />
          <Link
            to="/"
            className="inline-flex items-center rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700"
          >
            Analyze your own terms <ArrowRight className="ml-1.5 h-4 w-4" />
          </Link>
        </div>
      </div>

      <DecisionBrief brief={report.brief} editable={false} />

      <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="mb-4 text-lg font-bold text-navy-900">
          Evidence Explorer ({report.analysis.clauses.length})
        </h2>
        <div className="space-y-3">
          {report.analysis.clauses.map((clause) => (
            <details key={clause.id} className="rounded-lg border border-gray-200 p-3">
              <summary className="cursor-pointer list-none">
                <span className="flex flex-wrap items-center gap-2">
                  <span className={`rounded border px-2 py-0.5 text-xs font-semibold ${riskColor(clause.risk_level)}`}>
                    {clause.risk_level}
                  </span>
                  <span className="text-sm font-semibold text-navy-900">
                    {clause.category.replace(/_/g, " ")}
                  </span>
                  <span className="text-xs text-gray-400">{clause.source_location}</span>
                </span>
                <span className="mt-2 block text-sm text-gray-600">
                  {clause.original_text.slice(0, 220)}
                  {clause.original_text.length > 220 ? "…" : ""}
                </span>
              </summary>
              <div className="mt-3 space-y-2 border-t border-gray-100 pt-3">
                <p className="text-sm text-gray-700 whitespace-pre-wrap">{clause.original_text}</p>
                {clause.simplified_text && (
                  <p className="rounded-lg bg-blue-50 p-3 text-sm text-gray-700">
                    <span className="font-semibold">Plain English: </span>
                    {clause.simplified_text}
                  </p>
                )}
                {clause.risk_rationale && (
                  <p className="text-xs text-amber-700">{clause.risk_rationale}</p>
                )}
              </div>
            </details>
          ))}
        </div>
      </section>

      <div className="rounded-lg bg-gray-100 p-4 text-xs text-gray-500">
        {report.brief.disclaimer}
      </div>
    </div>
  );
}
