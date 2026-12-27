import { useParams, Link } from "react-router-dom";
import { useEffect, useState } from "react";
import { api, getAuthToken } from "@/services/api";
import { formatDate } from "@/utils/format";
import { RiskDistributionChart, CategoryDistributionChart } from "@/components/charts/RiskDistributionChart";
import { DecisionBrief } from "@/components/brief/DecisionBrief";
import { ShareDialog } from "@/components/brief/ShareDialog";
import { FileText, Download, ChevronRight, Share2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { toast } from "@/components/ui/toast";
import { Skeleton } from "@/components/ui/skeleton";
import type { Analysis, DecisionBrief as Brief, ReportFormat } from "@/types";

export function ResultsDashboard() {
  const { analysisId } = useParams<{ analysisId: string }>();
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [brief, setBrief] = useState<Brief | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [shareOpen, setShareOpen] = useState(false);
  const [exportFormat, setExportFormat] = useState<ReportFormat>("pdf");

  useEffect(() => {
    if (!analysisId) return;
    void load();
  }, [analysisId]);

  useEffect(() => {
    if (!getAuthToken()) return;
    let cancelled = false;
    api
      .getReportPreferences()
      .then((preferences) => {
        if (!cancelled) setExportFormat(preferences.default_format);
      })
      .catch(() => {
        // Fall back to PDF when preferences cannot be loaded.
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [analysisData, briefData] = await Promise.all([
        api.getAnalysis(Number(analysisId)),
        api.getBrief(Number(analysisId)),
      ]);
      setAnalysis(analysisData);
      setBrief(briefData);
    } catch (err: any) {
      setError(err.message || "Failed to load results");
      toast.error(err.message || "Failed to load results");
    } finally {
      setLoading(false);
    }
  };

  const handleExport = () => {
    const format = exportFormat;
    const label = format.toUpperCase();
    toast.promise(
      api.downloadReport(Number(analysisId), format).then(async (res) => {
        const blob = await res.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = downloadUrl;
        a.download = `clauseclear-brief-${analysisId}.${format}`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(downloadUrl);
        document.body.removeChild(a);
        return true;
      }),
      {
        loading: `Generating ${label} brief…`,
        success: `${label} brief downloaded`,
        error: `Failed to download ${label} brief`,
      },
    );
  };

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto py-10">
        <h1 className="text-2xl font-bold text-navy-900 mb-6">Decision Brief</h1>
        <div className="grid md:grid-cols-2 gap-6">
          <div className="bg-white rounded-xl border border-gray-200 p-6">
            <Skeleton variant="block" className="h-8 w-1/3 mb-3" />
            <div className="space-y-3">
              <div className="h-16 bg-gray-200 rounded-lg" />
              <div className="h-16 bg-gray-200 rounded-lg" />
            </div>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-6">
            <div className="h-48 bg-gray-200 rounded-lg" />
          </div>
        </div>
      </div>
    );
  }

  if (error || !analysis) {
    return (
      <div className="max-w-5xl mx-auto py-10 text-center">
        <p className="text-red-600">{error || "Analysis not found"}</p>
        <Button onClick={load}>Retry</Button>
      </div>
    );
  }

  const clauses = analysis.clauses || [];
  const dist = analysis.risk_distribution || {};

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Analysis Report</h1>
          <div className="flex flex-wrap items-center gap-2 text-sm text-gray-600">
            <span>{formatDate(analysis.created_at)}</span>
            <Badge variant="secondary">{analysis.llm_mode} mode</Badge>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to={`/compare?a=${analysis.id}`}
            className="inline-flex items-center rounded-md border border-gray-300 bg-white px-3 py-1.5 text-sm font-medium text-navy-900 hover:bg-gray-50"
          >
            <FileText className="w-4 h-4 mr-2" /> Compare Versions
          </Link>
          <Button variant="outline" size="sm" onClick={() => setShareOpen(true)}>
            <Share2 className="w-4 h-4 mr-2" /> Share
          </Button>
          <Button size="sm" onClick={handleExport}>
            <Download className="w-4 h-4 mr-2" /> Download {exportFormat.toUpperCase()}
          </Button>
        </div>
      </div>

      {brief ? (
        <DecisionBrief brief={brief} editable onShare={() => setShareOpen(true)} />
      ) : (
        <div className="bg-white rounded-xl border border-gray-200 p-6 shadow-sm">
          <h3 className="text-lg font-bold text-navy-900 mb-3">Executive Summary</h3>
          <p className="text-gray-700">{analysis.summary || "Summary not available."}</p>
          {analysis.llm_mode === "rule-based" && (
            <p className="text-xs text-gray-500 mt-3">
              Simplifications generated using rule-based fallback (no LLM configured).
            </p>
          )}
        </div>
      )}

      <div className="grid gap-6 md:grid-cols-2">
        <RiskDistributionChart distribution={dist} />
        <CategoryDistributionChart categories={getCategoryDistribution(clauses)} />
      </div>

      <div id="clause-explorer" className="bg-white rounded-xl border border-gray-200 p-6 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-bold text-navy-900">Evidence Explorer ({clauses.length})</h3>
          <span className="text-sm text-gray-500">
            {brief?.stats.high_or_critical ?? 0} high or critical
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="pb-2 text-gray-500 font-medium">Category</th>
                <th className="pb-2 text-gray-500 font-medium">Risk</th>
                <th className="pb-2 text-gray-500 font-medium">Original</th>
                <th className="pb-2 text-gray-500 font-medium">Simplified</th>
                <th className="pb-2 text-gray-500 font-medium text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {clauses.map((clause) => (
                <tr key={clause.id} className="border-b border-gray-100 hover:bg-gray-50 group">
                  <td className="py-3">
                    <span className="text-sm font-medium text-navy-900">
                      {clause.category.replace(/_/g, " ")}
                    </span>
                  </td>
                  <td className="py-3">
                    <Badge variant="default" className={riskColor(clause.risk_level)}>
                      {clause.risk_level}
                    </Badge>
                  </td>
                  <td className="py-3 max-w-[200px]">
                    <span className="text-gray-700">
                      {clause.original_text.slice(0, 120)}{clause.original_text.length > 120 ? "…" : ""}
                    </span>
                  </td>
                  <td className="py-3 max-w-[220px]">
                    <span className="text-gray-600">
                      {(clause.simplified_text || "—").slice(0, 120)}
                      {(clause.simplified_text || "").length > 120 ? "…" : ""}
                    </span>
                  </td>
                  <td className="py-3 text-right">
                    <Link
                      to={`/clause/${clause.id}`}
                      className="text-blue-600 text-xs hover:underline"
                    >
                      View <ChevronRight className="w-3 h-3 ml-1" />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <ShareDialog analysisId={analysis.id} open={shareOpen} onOpenChange={setShareOpen} />
    </div>
  );
}

function riskColor(level: string | null | undefined): string {
  switch (level) {
    case "LOW": return "text-green-700 bg-green-100 border-green-200";
    case "MEDIUM": return "text-amber-700 bg-amber-100 border-amber-200";
    case "HIGH": return "text-orange-700 bg-orange-100 border-orange-200";
    case "CRITICAL": return "text-red-700 bg-red-100 border-red-200";
    default: return "text-gray-600 bg-gray-100 border-gray-200";
  }
}

function getCategoryDistribution(clauses: any[]): Record<string, number> {
  const cats: Record<string, number> = {};
  clauses.forEach((c) => {
    cats[c.category] = (cats[c.category] || 0) + 1;
  });
  return cats;
}
