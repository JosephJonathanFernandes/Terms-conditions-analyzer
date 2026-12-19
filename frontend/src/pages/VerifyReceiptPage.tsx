import { useRef, useState } from "react";
import { BadgeCheck, FileJson, ShieldAlert, Upload } from "lucide-react";
import type { ReceiptVerification } from "@/types";
import { api } from "@/services/api";
import { Button } from "@/components/ui/button";

export function VerifyReceiptPage() {
  const [text, setText] = useState("");
  const [result, setResult] = useState<ReceiptVerification | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [verifying, setVerifying] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  const handleFile = async (file: File | undefined) => {
    if (!file) return;
    try {
      const content = await file.text();
      setText(content);
      setResult(null);
      setError(null);
    } catch {
      setError("Could not read that file.");
    }
  };

  const verify = async () => {
    setError(null);
    setResult(null);
    let parsed: unknown;
    try {
      parsed = JSON.parse(text);
    } catch {
      setError("That does not look like valid JSON. Paste the full receipt file.");
      return;
    }
    setVerifying(true);
    try {
      const outcome = await api.verifyReceipt(parsed);
      setResult(outcome);
    } catch (err: any) {
      setError(err?.message || "Could not reach the verification service.");
    } finally {
      setVerifying(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="rounded-2xl border border-gray-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-2">
          <BadgeCheck className="h-6 w-6 text-blue-600" />
          <h1 className="text-2xl font-bold text-navy-900">Verify a Terms Receipt</h1>
        </div>
        <p className="mt-2 text-sm text-gray-600">
          A Terms Receipt is a signed snapshot of what ClauseClear saw in a document at a point in
          time: the source, its grade, a SHA-256 hash of the extracted text, and an HMAC-SHA256
          signature from the server that issued it. Paste a receipt or load the downloaded JSON file
          to check that it was issued here and has not been edited.
        </p>
        <p className="mt-2 text-xs text-gray-500">
          No account is needed. The receipt is checked locally against this ClauseClear server; its
          contents are not stored.
        </p>

        <div className="mt-5">
          <div className="mb-1 flex items-center justify-between gap-2">
            <label htmlFor="receipt-json" className="text-sm font-medium text-gray-700">
              Receipt JSON
            </label>
            <div>
              <input
                ref={fileInput}
                type="file"
                accept=".json,application/json"
                className="hidden"
                onChange={(e) => void handleFile(e.target.files?.[0])}
              />
              <Button variant="outline" size="sm" onClick={() => fileInput.current?.click()}>
                <Upload className="mr-1.5 h-4 w-4" /> Load file
              </Button>
            </div>
          </div>
          <textarea
            id="receipt-json"
            className="input min-h-[180px] w-full font-mono text-xs"
            placeholder={'{\n  "receipt_version": 1,\n  ...\n}'}
            value={text}
            onChange={(e) => {
              setText(e.target.value);
              setResult(null);
              setError(null);
            }}
          />
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          <Button onClick={() => void verify()} disabled={verifying || !text.trim()}>
            <FileJson className="mr-1.5 h-4 w-4" />
            {verifying ? "Verifying…" : "Verify receipt"}
          </Button>
          {text && (
            <Button
              variant="outline"
              onClick={() => {
                setText("");
                setResult(null);
                setError(null);
              }}
            >
              Clear
            </Button>
          )}
        </div>

        {error && (
          <p role="alert" className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </p>
        )}
      </div>

      {result && (
        <section
          aria-label="Verification result"
          className={`rounded-2xl border p-6 shadow-sm ${
            result.valid
              ? "border-green-200 bg-green-50/60"
              : "border-red-200 bg-red-50/60"
          }`}
        >
          <div className="flex items-start gap-3">
            {result.valid ? (
              <BadgeCheck className="mt-0.5 h-6 w-6 shrink-0 text-green-600" />
            ) : (
              <ShieldAlert className="mt-0.5 h-6 w-6 shrink-0 text-red-600" />
            )}
            <div className="min-w-0">
              <h2 className={`text-lg font-bold ${result.valid ? "text-green-800" : "text-red-800"}`}>
                {result.valid ? "Receipt verified" : "Receipt could not be verified"}
              </h2>
              <p className="mt-1 text-sm text-gray-700">{result.reason}</p>
            </div>
          </div>

          {result.valid && (
            <dl className="mt-4 grid gap-3 sm:grid-cols-2">
              <Detail label="Analysis" value={String(result.analysis_id ?? "—")} />
              <Detail label="Issued" value={formatIssued(result.issued_at)} />
              <Detail label="Grade" value={`${result.grade ?? "—"} (${result.score ?? "—"}/100)`} />
              <Detail label="Clauses" value={String(result.clause_count ?? "—")} />
              {result.document_sha256 && (
                <div className="sm:col-span-2">
                  <dt className="text-xs font-semibold uppercase tracking-wider text-gray-500">
                    Document SHA-256
                  </dt>
                  <dd className="mt-1 break-all font-mono text-xs text-gray-700">
                    {result.document_sha256}
                  </dd>
                </div>
              )}
            </dl>
          )}
        </section>
      )}
    </div>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-xs font-semibold uppercase tracking-wider text-gray-500">{label}</dt>
      <dd className="mt-1 text-sm font-medium text-navy-900">{value}</dd>
    </div>
  );
}

function formatIssued(value?: string): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}
