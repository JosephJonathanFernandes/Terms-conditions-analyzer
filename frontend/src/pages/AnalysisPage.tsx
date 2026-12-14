import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { api } from "@/services/api";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { toast } from "@/components/ui/toast";

/**
 * Compatibility route for /analysis/:documentId.
 *
 * Ingestion produces a document, not an analysis. This page resolves the
 * document to its newest analysis (or runs one) and redirects to the report.
 */
export function AnalysisPage() {
  const { documentId } = useParams<{ documentId: string }>();
  const navigate = useNavigate();
  const [error, setError] = useState("");

  useEffect(() => {
    if (documentId) void resolve();
  }, [documentId]);

  const resolve = async () => {
    setError("");
    try {
      const existing = await api.getDocumentAnalysis(Number(documentId));
      navigate(`/results/${existing.id}`, { replace: true });
    } catch {
      try {
        const analysis = await api.analyze(Number(documentId));
        navigate(`/results/${analysis.id}`, { replace: true });
      } catch (err: any) {
        const message = err.message || "Analysis failed";
        setError(message);
        toast.error(message);
      }
    }
  };

  if (error) {
    return (
      <div className="max-w-2xl mx-auto py-20 text-center">
        <h2 className="text-lg font-bold text-navy-900 mb-2">Analysis failed</h2>
        <p className="text-gray-600 mb-4">{error}</p>
        <Button onClick={resolve}>Retry</Button>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto py-20 text-center">
      <Loader2 className="w-12 h-12 animate-spin mx-auto mb-4 text-blue-600" />
      <h2 className="text-lg font-bold text-navy-900">Analyzing document…</h2>
      <p className="text-gray-600">Detecting clauses and assessing risk.</p>
    </div>
  );
}
