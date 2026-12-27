import { useEffect, useState, type FormEvent } from "react";
import { Loader2, Save, SlidersHorizontal } from "lucide-react";
import { api } from "@/services/api";
import { formatDate } from "@/utils/format";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { toast } from "@/components/ui/toast";
import type {
  LensPriority,
  ReportFormat,
  ReportPreferences,
  RightsFramework,
} from "@/types";

const ALL_PRIORITIES: LensPriority[] = [
  "privacy",
  "money",
  "disputes",
  "ownership",
  "exit",
];

const FORMAT_OPTIONS: Array<{ value: ReportFormat; label: string }> = [
  { value: "pdf", label: "PDF" },
  { value: "txt", label: "TXT" },
  { value: "json", label: "JSON" },
];

const FRAMEWORK_OPTIONS: Array<{ value: "" | RightsFramework; label: string }> = [
  { value: "", label: "Auto-detect from the document" },
  { value: "gdpr", label: "GDPR (EU / UK)" },
  { value: "ccpa", label: "CCPA / CPRA (California)" },
  { value: "lgpd", label: "LGPD (Brazil)" },
  { value: "pipeda", label: "PIPEDA (Canada)" },
];

const PRIORITY_OPTIONS: Array<{ id: LensPriority; label: string }> = [
  { id: "privacy", label: "Privacy & data" },
  { id: "money", label: "Money & renewal" },
  { id: "disputes", label: "Disputes & liability" },
  { id: "ownership", label: "Content & ownership" },
  { id: "exit", label: "Exit & changes" },
];

function toPrioritySelection(priorities: LensPriority[] | undefined): LensPriority[] {
  const valid = ALL_PRIORITIES.filter((id) => priorities?.includes(id));
  return valid.length > 0 ? valid : [...ALL_PRIORITIES];
}

export function PreferencesPage() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [defaultFormat, setDefaultFormat] = useState<ReportFormat>("pdf");
  const [rightsFramework, setRightsFramework] = useState<"" | RightsFramework>("");
  const [priorities, setPriorities] = useState<LensPriority[]>(ALL_PRIORITIES);
  const [updatedAt, setUpdatedAt] = useState<string | null>(null);

  const applyPreferences = (preferences: ReportPreferences) => {
    setDefaultFormat(preferences.default_format);
    setRightsFramework(preferences.rights_framework ?? "");
    setPriorities(toPrioritySelection(preferences.lens_priorities));
    setUpdatedAt(preferences.updated_at);
  };

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      applyPreferences(await api.getReportPreferences());
    } catch (err: any) {
      setError(err.message || "Could not load your report preferences.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    api
      .getReportPreferences()
      .then((preferences) => {
        if (cancelled) return;
        setDefaultFormat(preferences.default_format);
        setRightsFramework(preferences.rights_framework ?? "");
        setPriorities(toPrioritySelection(preferences.lens_priorities));
        setUpdatedAt(preferences.updated_at);
        setLoading(false);
      })
      .catch((err: any) => {
        if (cancelled) return;
        setError(err.message || "Could not load your report preferences.");
        setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const togglePriority = (id: LensPriority) => {
    setPriorities((current) => {
      if (current.includes(id)) {
        if (current.length === 1) return current;
        return ALL_PRIORITIES.filter((item) => item !== id && current.includes(item));
      }
      return ALL_PRIORITIES.filter((item) => item === id || current.includes(item));
    });
  };

  const save = async (event: FormEvent) => {
    event.preventDefault();
    if (priorities.length === 0) {
      toast.error("Select at least one priority");
      return;
    }
    setSaving(true);
    try {
      const saved = await api.updateReportPreferences({
        default_format: defaultFormat,
        rights_framework: rightsFramework || null,
        lens_priorities: priorities,
      });
      applyPreferences(saved);
      toast.success("Report preferences saved");
    } catch (err: any) {
      toast.error(err.message || "Could not save report preferences");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-2xl mx-auto space-y-6">
        <Skeleton variant="text" className="h-8 w-64" />
        <div className="rounded-xl border border-gray-200 bg-white p-6 space-y-4">
          <Skeleton variant="text" className="w-1/3" />
          <Skeleton variant="block" className="h-10 w-full" />
          <Skeleton variant="text" className="w-1/3" />
          <Skeleton variant="block" className="h-10 w-full" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-2xl mx-auto py-10 text-center">
        <div role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
        <Button onClick={load}>Retry</Button>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <div className="flex items-center gap-2">
          <SlidersHorizontal className="h-6 w-6 text-blue-600" />
          <h1 className="text-2xl font-bold text-navy-900">Report preferences</h1>
        </div>
        <p className="mt-1 text-sm text-gray-600">
          Save defaults for your Decision Briefs. They apply whenever you review or export one.
        </p>
      </div>

      <form
        onSubmit={save}
        className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm space-y-6"
      >
        <div>
          <label htmlFor="default-format" className="block text-sm font-medium text-gray-700">
            Default export format
          </label>
          <select
            id="default-format"
            className="input mt-2"
            value={defaultFormat}
            onChange={(event) => setDefaultFormat(event.target.value as ReportFormat)}
          >
            {FORMAT_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          <p className="mt-1 text-xs text-gray-500">
            Sets the download button on the Results dashboard. The button reads{" "}
            <span className="font-medium">Download {defaultFormat.toUpperCase()}</span>.
          </p>
        </div>

        <div>
          <label htmlFor="rights-framework" className="block text-sm font-medium text-gray-700">
            Default rights framework
          </label>
          <select
            id="rights-framework"
            className="input mt-2"
            value={rightsFramework}
            onChange={(event) =>
              setRightsFramework(event.target.value as "" | RightsFramework)
            }
          >
            {FRAMEWORK_OPTIONS.map((option) => (
              <option key={option.value || "auto"} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          <p className="mt-1 text-xs text-gray-500">
            Pre-selects the law in the rights-request letter dialog. Auto-detect keeps the
            first framework found in the document.
          </p>
        </div>

        <div>
          <p className="text-sm font-medium text-gray-700" id="priorities-label">
            Default priority lens
          </p>
          <div
            className="mt-2 flex flex-wrap gap-2"
            role="group"
            aria-labelledby="priorities-label"
          >
            {PRIORITY_OPTIONS.map((option) => {
              const active = priorities.includes(option.id);
              const onlyOne = active && priorities.length === 1;
              return (
                <button
                  key={option.id}
                  type="button"
                  aria-pressed={active}
                  disabled={onlyOne}
                  onClick={() => togglePriority(option.id)}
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
          <p className="mt-1 text-xs text-gray-500">
            Pre-selects priorities in the Priority lens. At least one stays selected.
          </p>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-gray-200 pt-4">
          <p className="text-xs text-gray-500">
            {updatedAt ? `Last saved ${formatDate(updatedAt)}` : "Using default preferences"}
          </p>
          <Button type="submit" disabled={saving}>
            {saving ? (
              <Loader2 className="mr-1.5 h-4 w-4 animate-spin" />
            ) : (
              <Save className="mr-1.5 h-4 w-4" />
            )}
            {saving ? "Saving…" : "Save preferences"}
          </Button>
        </div>
      </form>
    </div>
  );
}
