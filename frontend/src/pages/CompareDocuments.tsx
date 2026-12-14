import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "@/services/api";
import { categoryLabel, formatDate, riskColor } from "@/utils/format";
import { ArrowRightLeft, FileDiff } from "lucide-react";
import { Button } from "@/components/ui/button";
import { toast } from "@/components/ui/toast";
import type { ClauseDiff, ComparisonResponse, HistoryItem } from "@/types";

export function CompareDocuments() {
  const [searchParams] = useSearchParams();
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [analysisIdA, setAnalysisIdA] = useState(searchParams.get("a") || "");
  const [analysisIdB, setAnalysisIdB] = useState("");
  const [result, setResult] = useState<ComparisonResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    loadHistory();
  }, []);

  const loadHistory = async () => {
    try {
      const data = await api.history();
      setItems(data);
      setAnalysisIdA((current) => {
        if (current) return current;
        return data[0] ? String(data[0].id) : "";
      });
      setAnalysisIdB((current) => {
        if (current) return current;
        const requested = searchParams.get("b");
        if (requested && data.some((item) => String(item.id) === requested)) return requested;
        const first = searchParams.get("a");
        const other = data.find((item) => String(item.id) !== first);
        return other ? String(other.id) : "";
      });
    } catch (err: any) {
      toast.error(err.message || "Failed to load analysis history");
    } finally {
      setLoadingHistory(false);
    }
  };

  const handleCompare = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    setResult(null);
    try {
      const res = await api.compare(Number(analysisIdA), Number(analysisIdB));
      setResult(res);
      if (res.counts?.total === 0) {
        toast.info("No differences detected between the two documents");
      } else {
        toast.success("Comparison complete");
      }
    } catch (err: any) {
      setError(err.message || "Comparison failed");
      toast.error(err.message || "Comparison failed");
    } finally {
      setLoading(false);
    }
  };

  const labelFor = (item: HistoryItem) => `${item.filename} — ${formatDate(item.created_at)}`;

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="bg-white rounded-xl border border-gray-200 p-6 shadow-sm">
        <div className="flex items-center gap-2 mb-4">
          <ArrowRightLeft className="w-5 h-5 text-blue-600" />
          <h2 className="text-xl font-bold text-navy-900">Compare Versions</h2>
        </div>
        <p className="text-gray-600 text-sm mb-6">
          See exactly which clauses were added, removed, or rewritten between two
          analyses — including whether the revision raised or lowered risk.
        </p>

        {loadingHistory ? (
          <p className="text-sm text-gray-500">Loading saved analyses…</p>
        ) : items.length < 2 ? (
          <div className="rounded-lg border border-dashed border-gray-300 p-6 text-center">
            <FileDiff className="w-8 h-8 text-gray-400 mx-auto mb-2" />
            <p className="text-sm text-gray-600">
              You need at least two saved analyses to compare versions. Analyze the
              same policy at two points in time, then return here.
            </p>
          </div>
        ) : (
          <form onSubmit={handleCompare} className="grid md:grid-cols-3 gap-4 items-end">
            <div className="flex flex-col">
              <label className="text-sm font-medium text-gray-700 mb-1">Earlier version</label>
              <select className="input" value={analysisIdA} onChange={(e) => setAnalysisIdA(e.target.value)}>
                <option value="">Select an analysis…</option>
                {items.map((item) => (
                  <option key={item.id} value={item.id}>{labelFor(item)}</option>
                ))}
              </select>
            </div>
            <div className="flex flex-col">
              <label className="text-sm font-medium text-gray-700 mb-1">Later version</label>
              <select className="input" value={analysisIdB} onChange={(e) => setAnalysisIdB(e.target.value)}>
                <option value="">Select an analysis…</option>
                {items.map((item) => (
                  <option key={item.id} value={item.id}>{labelFor(item)}</option>
                ))}
              </select>
            </div>
            <Button
              type="submit"
              className="w-full"
              disabled={loading || !analysisIdA || !analysisIdB || analysisIdA === analysisIdB}
            >
              {loading ? "Comparing…" : "Compare"}
            </Button>
          </form>
        )}

        {error && (
          <div className="mt-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-800 text-sm">
            {error}
          </div>
        )}
      </div>

      {result && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-gray-200 p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h3 className="text-lg font-bold text-navy-900">Change Summary</h3>
              <div className="flex gap-2 text-xs">
                <CountBadge label="Added" value={result.counts?.added ?? result.added.length} tone="green" />
                <CountBadge label="Removed" value={result.counts?.removed ?? result.removed.length} tone="red" />
                <CountBadge label="Rewritten" value={result.counts?.modified ?? result.modified.length} tone="amber" />
              </div>
            </div>
            {result.impact_summary && (
              <p className="mt-4 p-4 rounded-lg bg-blue-50 border border-blue-100 text-blue-900 text-sm">
                {result.impact_summary}
              </p>
            )}
            {result.risk_changes && (
              <p className="mt-3 text-sm text-gray-600">
                Risk raised in {result.risk_changes.escalated} change(s), lowered in{" "}
                {result.risk_changes.reduced}, unchanged in {result.risk_changes.unchanged}.
              </p>
            )}
          </div>

          <ChangeSection
            title="Added clauses"
            tone="green"
            items={result.added}
            empty="No clauses were added."
            side="b"
          />
          <ChangeSection
            title="Removed clauses"
            tone="red"
            items={result.removed}
            empty="No clauses were removed."
            side="a"
          />
          <ChangeSection
            title="Rewritten clauses"
            tone="amber"
            items={result.modified}
            empty="No clauses were rewritten."
            side="both"
          />
        </div>
      )}
    </div>
  );
}

function CountBadge({ label, value, tone }: { label: string; value: number; tone: string }) {
  const colors: Record<string, string> = {
    green: "bg-green-50 text-green-700 border-green-200",
    red: "bg-red-50 text-red-700 border-red-200",
    amber: "bg-amber-50 text-amber-700 border-amber-200",
  };
  return (
    <span className={`px-2.5 py-1 rounded-full border font-medium ${colors[tone]}`}>
      {value} {label}
    </span>
  );
}

function ChangeSection({
  title,
  tone,
  items,
  empty,
  side,
}: {
  title: string;
  tone: string;
  items: ClauseDiff[];
  empty: string;
  side: "a" | "b" | "both";
}) {
  const toneClasses: Record<string, string> = {
    green: "border-green-200 bg-green-50/40",
    red: "border-red-200 bg-red-50/40",
    amber: "border-amber-200 bg-amber-50/40",
  };
  return (
    <section className={`rounded-xl border p-5 ${toneClasses[tone] || "border-gray-200 bg-white"}`}>
      <h3 className="text-sm font-bold uppercase tracking-wider text-navy-900 mb-3">
        {title} ({items.length})
      </h3>
      {items.length === 0 ? (
        <p className="text-sm text-gray-500">{empty}</p>
      ) : (
        <div className="space-y-4">
          {items.map((item) => (
            <article key={`${item.clause_id}-${item.category}-${item.change_type}`} className="bg-white rounded-lg border border-gray-200 p-4">
              <div className="flex flex-wrap items-center gap-2 mb-2">
                <span className="text-sm font-semibold text-navy-900">
                  {categoryLabel(item.category)}
                </span>
                {item.risk_level_a && (
                  <span className={`text-[11px] px-2 py-0.5 rounded border ${riskColor(item.risk_level_a)}`}>
                    before: {item.risk_level_a}
                  </span>
                )}
                {item.risk_level_b && (
                  <span className={`text-[11px] px-2 py-0.5 rounded border ${riskColor(item.risk_level_b)}`}>
                    after: {item.risk_level_b}
                  </span>
                )}
                {typeof item.risk_delta === "number" && item.risk_delta !== 0 && (
                  <span className={`text-[11px] px-2 py-0.5 rounded-full border ${item.risk_delta > 0 ? "bg-red-50 text-red-700 border-red-200" : "bg-green-50 text-green-700 border-green-200"}`}>
                    risk {item.risk_delta > 0 ? "increased" : "decreased"}
                  </span>
                )}
              </div>
              {side !== "b" && item.text_a && (
                <div className="mb-2">
                  <p className="text-[11px] uppercase tracking-wider text-gray-400 mb-1">Before</p>
                  <p className="text-sm text-gray-700 line-through decoration-red-300">{item.text_a}</p>
                </div>
              )}
              {side !== "a" && item.text_b && (
                <div>
                  <p className="text-[11px] uppercase tracking-wider text-gray-400 mb-1">After</p>
                  <p className="text-sm text-gray-700">{item.text_b}</p>
                </div>
              )}
              {item.impact && <p className="text-xs text-gray-500 mt-2">{item.impact}</p>}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
