import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bell,
  CalendarClock,
  CheckCircle2,
  Eye,
  Loader2,
  Mail,
  Plus,
  RefreshCw,
  Trash2,
} from "lucide-react";
import { api } from "@/services/api";
import { categoryLabel, formatDate, riskColor } from "@/utils/format";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { toast } from "@/components/ui/toast";
import type { Watch, WatchEvent, WatchNotificationPreference } from "@/types";

export function WatchlistPage() {
  const [watches, setWatches] = useState<Watch[]>([]);
  const [loading, setLoading] = useState(true);
  const [url, setUrl] = useState("");
  const [label, setLabel] = useState("");
  const [interval, setIntervalDays] = useState("7");
  const [creating, setCreating] = useState(false);
  const [checking, setChecking] = useState<number | null>(null);
  const [checkingAll, setCheckingAll] = useState(false);
  const [selected, setSelected] = useState<Watch | null>(null);
  const [events, setEvents] = useState<WatchEvent[]>([]);
  const [eventsLoading, setEventsLoading] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<Watch | null>(null);
  const [notifications, setNotifications] = useState<WatchNotificationPreference | null>(null);
  const [savingNotifications, setSavingNotifications] = useState(false);

  useEffect(() => {
    void load();
    void loadNotifications();
  }, []);

  const load = async () => {
    setLoading(true);
    try {
      setWatches(await api.listWatches());
    } catch (err: any) {
      toast.error(err.message || "Could not load your watchlist");
    } finally {
      setLoading(false);
    }
  };

  const loadNotifications = async () => {
    try {
      setNotifications(await api.watchNotifications());
    } catch {
      // Email preferences are optional; the watchlist still works without them.
    }
  };

  const toggleNotifications = async () => {
    if (!notifications) return;
    setSavingNotifications(true);
    try {
      const updated = await api.setWatchNotifications(!notifications.enabled);
      setNotifications(updated);
      toast.success(
        updated.enabled
          ? "Email alerts enabled for watch changes"
          : "Email alerts turned off"
      );
    } catch (err: any) {
      toast.error(err.message || "Could not update email preferences");
    } finally {
      setSavingNotifications(false);
    }
  };

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;
    setCreating(true);
    try {
      const watch = await api.createWatch(url.trim(), label.trim() || undefined, Number(interval));
      setWatches((current) => [watch, ...current.filter((item) => item.id !== watch.id)]);
      setUrl("");
      setLabel("");
      if (watch.last_status === "error") {
        toast.error(watch.last_error || "The first check failed. You can retry from the list.");
      } else {
        toast.success("Watch created — first snapshot captured");
      }
    } catch (err: any) {
      toast.error(err.message || "Could not create the watch");
    } finally {
      setCreating(false);
    }
  };

  const checkOne = async (watch: Watch) => {
    setChecking(watch.id);
    try {
      const result = await api.checkWatch(watch.id);
      setWatches((current) => current.map((item) => (item.id === watch.id ? result.watch : item)));
      window.dispatchEvent(new Event("clauseclear:watch-events"));
      if (result.watch.last_status === "error") {
        toast.error(result.watch.last_error || "Check failed");
      } else if (result.changed) {
        toast.success(result.event?.summary || "Change detected");
        await openEvents(result.watch);
      } else {
        toast.info("No changes detected");
      }
    } catch (err: any) {
      toast.error(err.message || "Check failed");
    } finally {
      setChecking(null);
    }
  };

  const checkAll = async () => {
    setCheckingAll(true);
    try {
      const results = await api.checkAllWatches(true);
      await load();
      window.dispatchEvent(new Event("clauseclear:watch-events"));
      const changed = results.filter((result) => result.changed).length;
      toast.success(
        results.length === 0
          ? "No watches are due yet"
          : `Checked ${results.length} URL(s); ${changed} changed`
      );
    } catch (err: any) {
      toast.error(err.message || "Bulk check failed");
    } finally {
      setCheckingAll(false);
    }
  };

  const openEvents = async (watch: Watch) => {
    setSelected(watch);
    setEvents([]);
    setEventsLoading(true);
    try {
      const data = await api.watchEvents(watch.id);
      setEvents(data);
      await api.markWatchEventsSeen(watch.id);
      window.dispatchEvent(new Event("clauseclear:watch-events"));
      setWatches((current) =>
        current.map((item) => (item.id === watch.id ? { ...item, unread_events: 0 } : item))
      );
    } catch (err: any) {
      toast.error(err.message || "Could not load change history");
    } finally {
      setEventsLoading(false);
    }
  };

  const toggleActive = async (watch: Watch) => {
    try {
      const updated = await api.updateWatch(watch.id, { is_active: !watch.is_active });
      setWatches((current) => current.map((item) => (item.id === watch.id ? updated : item)));
    } catch (err: any) {
      toast.error(err.message || "Could not update the watch");
    }
  };

  const remove = async () => {
    if (!deleteTarget) return;
    try {
      await api.deleteWatch(deleteTarget.id);
      setWatches((current) => current.filter((item) => item.id !== deleteTarget.id));
      window.dispatchEvent(new Event("clauseclear:watch-events"));
      toast.success("Watch removed");
    } catch (err: any) {
      toast.error(err.message || "Could not remove the watch");
    } finally {
      setDeleteTarget(null);
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Watchlist</h1>
          <p className="text-sm text-gray-600">
            Track terms pages over time. ClauseClear re-fetches each URL and explains
            exactly what changed.
          </p>
        </div>
        <Button variant="outline" onClick={checkAll} disabled={checkingAll || watches.length === 0}>
          <RefreshCw className={`mr-2 h-4 w-4 ${checkingAll ? "animate-spin" : ""}`} />
          {checkingAll ? "Checking…" : "Check due now"}
        </Button>
      </div>

      {notifications && (
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
          <div className="flex items-start gap-3">
            <Mail className="mt-0.5 h-5 w-5 shrink-0 text-blue-600" />
            <div>
              <p className="text-sm font-semibold text-navy-900">
                Email me when watched terms change
              </p>
              <p className="mt-0.5 text-xs text-gray-500">
                One digest per check, sent to {notifications.email} by the scheduled sweep
                when the server has SMTP configured.
              </p>
            </div>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={notifications.enabled}
            aria-label="Email me when watched terms change"
            onClick={toggleNotifications}
            disabled={savingNotifications}
            className={`relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors disabled:opacity-60 ${
              notifications.enabled ? "bg-blue-600" : "bg-gray-300"
            }`}
          >
            <span
              className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${
                notifications.enabled ? "translate-x-6" : "translate-x-1"
              }`}
            />
          </button>
        </div>
      )}

      <form onSubmit={create} className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-gray-600">
          <Plus className="h-4 w-4" /> Add a terms page
        </h2>
        <div className="grid gap-3 md:grid-cols-[2fr_1fr_auto]">
          <div>
            <label className="mb-1 block text-sm font-medium text-gray-700">Terms or privacy URL</label>
            <input
              className="input"
              placeholder="https://example.com/terms"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-gray-700">Label (optional)</label>
            <input
              className="input"
              placeholder="Example service"
              value={label}
              onChange={(e) => setLabel(e.target.value)}
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-gray-700">Re-check every</label>
            <select className="input" value={interval} onChange={(e) => setIntervalDays(e.target.value)}>
              <option value="1">Day</option>
              <option value="7">Week</option>
              <option value="14">2 weeks</option>
              <option value="30">Month</option>
              <option value="90">Quarter</option>
            </select>
          </div>
        </div>
        <div className="mt-3 flex items-center justify-between gap-3">
          <p className="text-xs text-gray-500">
            The first snapshot is captured immediately. Scheduled checks can run from the
            included CLI sweep (cron or Task Scheduler).
          </p>
          <Button type="submit" disabled={creating || !url.trim()}>
            {creating ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Plus className="mr-2 h-4 w-4" />}
            {creating ? "Capturing first snapshot…" : "Add watch"}
          </Button>
        </div>
      </form>

      {loading ? (
        <div className="rounded-xl border border-gray-200 bg-white p-10 text-center text-sm text-gray-500">
          Loading your watchlist…
        </div>
      ) : watches.length === 0 ? (
        <div className="rounded-xl border border-dashed border-gray-300 bg-white p-10 text-center">
          <Bell className="mx-auto mb-3 h-9 w-9 text-gray-400" />
          <h2 className="text-lg font-bold text-navy-900">No watched pages yet</h2>
          <p className="mt-1 text-sm text-gray-600">
            Add a terms URL above. When the company changes it, you will see the exact
            clause diff instead of having to re-read the whole policy.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {watches.map((watch) => (
            <article key={watch.id} className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="truncate text-base font-bold text-navy-900">
                      {watch.label || watch.url}
                    </h2>
                    <StatusBadge status={watch.last_status} />
                    {watch.unread_events > 0 && (
                      <span className="rounded-full bg-blue-600 px-2 py-0.5 text-[11px] font-bold text-white">
                        {watch.unread_events} new
                      </span>
                    )}
                    {!watch.is_active && (
                      <span className="rounded-full bg-gray-100 px-2 py-0.5 text-[11px] font-medium text-gray-500">
                        paused
                      </span>
                    )}
                  </div>
                  <a
                    href={watch.url}
                    target="_blank"
                    rel="noreferrer noopener"
                    className="mt-1 block truncate text-xs text-blue-600 hover:underline"
                  >
                    {watch.url}
                  </a>
                  <p className="mt-1 text-xs text-gray-500">
                    Every {watch.check_interval_days} day(s) • last checked{" "}
                    {watch.last_checked_at ? formatDate(watch.last_checked_at) : "never"}
                    {watch.last_change_at ? ` • changed ${formatDate(watch.last_change_at)}` : ""}
                  </p>
                  {watch.last_status === "error" && watch.last_error && (
                    <p className="mt-2 rounded-lg bg-red-50 p-2 text-xs text-red-700">{watch.last_error}</p>
                  )}
                </div>
                <div className="flex flex-wrap gap-2">
                  {watch.last_analysis_id && (
                    <Link
                      to={`/results/${watch.last_analysis_id}`}
                      className="inline-flex h-9 items-center rounded-md border border-gray-300 bg-white px-3 text-sm font-medium hover:bg-gray-50"
                    >
                      <Eye className="mr-1.5 h-4 w-4" /> Latest
                    </Link>
                  )}
                  <Button variant="outline" size="sm" onClick={() => openEvents(watch)}>
                    <Bell className="mr-1.5 h-4 w-4" /> Changes
                  </Button>
                  <Button size="sm" onClick={() => checkOne(watch)} disabled={checking === watch.id}>
                    <RefreshCw className={`mr-1.5 h-4 w-4 ${checking === watch.id ? "animate-spin" : ""}`} />
                    {checking === watch.id ? "Checking…" : "Check now"}
                  </Button>
                  <Button variant="ghost" size="sm" onClick={() => toggleActive(watch)}>
                    {watch.is_active ? "Pause" : "Resume"}
                  </Button>
                  <button
                    onClick={() => setDeleteTarget(watch)}
                    className="rounded p-2 text-gray-400 hover:bg-red-50 hover:text-red-600"
                    aria-label="Delete watch"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      <Dialog open={Boolean(selected)} onOpenChange={(open) => !open && setSelected(null)}>
        <h3 className="text-lg font-bold text-navy-900">Change history</h3>
        <p className="mt-1 truncate text-sm text-gray-600">{selected?.label || selected?.url}</p>
        <div className="mt-4 max-h-[60vh] space-y-3 overflow-y-auto pr-1">
          {eventsLoading ? (
            <p className="text-sm text-gray-500">Loading…</p>
          ) : events.length === 0 ? (
            <p className="rounded-lg border border-dashed border-gray-300 p-4 text-sm text-gray-500">
              No checks recorded yet.
            </p>
          ) : (
            events.map((event) => (
              <div key={event.id} className="rounded-lg border border-gray-200 p-3">
                <div className="flex flex-wrap items-center gap-2">
                  <EventBadge type={event.change_type} />
                  <span className="text-xs text-gray-500">{formatDate(event.created_at)}</span>
                  {event.analysis_id && (
                    <Link
                      to={`/results/${event.analysis_id}`}
                      className="ml-auto text-xs font-medium text-blue-600 hover:underline"
                    >
                      Open report →
                    </Link>
                  )}
                </div>
                <p className="mt-2 text-sm text-gray-700">{event.summary}</p>
                {event.diff && (
                  <div className="mt-2 space-y-1 text-xs text-gray-600">
                    <p>
                      {event.diff.counts?.added ?? event.diff.added?.length ?? 0} added •{" "}
                      {event.diff.counts?.removed ?? event.diff.removed?.length ?? 0} removed •{" "}
                      {event.diff.counts?.modified ?? event.diff.modified?.length ?? 0} rewritten
                    </p>
                    <div className="flex flex-wrap gap-1">
                      {[
                        ...(event.diff.added || []),
                        ...(event.diff.removed || []),
                        ...(event.diff.modified || []),
                      ]
                        .slice(0, 8)
                        .map((item, index) => (
                          <span
                            key={`${item.clause_id}-${index}`}
                            className={`rounded border px-1.5 py-0.5 text-[11px] ${riskColor(item.risk_level_b || item.risk_level_a || "LOW")}`}
                          >
                            {categoryLabel(item.category)} ({item.change_type})
                          </span>
                        ))}
                    </div>
                    {event.previous_analysis_id && event.analysis_id && (
                      <Link
                        to={`/compare?a=${event.previous_analysis_id}&b=${event.analysis_id}`}
                        className="inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:underline"
                      >
                        <CalendarClock className="h-3.5 w-3.5" /> Full side-by-side diff
                      </Link>
                    )}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      </Dialog>

      <Dialog open={Boolean(deleteTarget)} onOpenChange={(open) => !open && setDeleteTarget(null)}>
        <h3 className="text-lg font-bold text-navy-900">Remove this watch?</h3>
        <p className="mt-2 text-sm text-gray-600">
          The saved snapshots and reports stay in your history. Only future checks stop.
        </p>
        <div className="mt-5 flex justify-end gap-2">
          <Button variant="outline" onClick={() => setDeleteTarget(null)}>Cancel</Button>
          <Button variant="destructive" onClick={remove}>Remove</Button>
        </div>
      </Dialog>
    </div>
  );
}

function StatusBadge({ status }: { status: Watch["last_status"] }) {
  const styles: Record<string, string> = {
    pending: "bg-gray-100 text-gray-600 border-gray-200",
    first_check: "bg-blue-50 text-blue-700 border-blue-200",
    changed: "bg-amber-50 text-amber-700 border-amber-200",
    unchanged: "bg-green-50 text-green-700 border-green-200",
    error: "bg-red-50 text-red-700 border-red-200",
  };
  const labels: Record<string, string> = {
    pending: "Pending",
    first_check: "Snapshot saved",
    changed: "Changed",
    unchanged: "No change",
    error: "Check failed",
  };
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${styles[status] || styles.pending}`}>
      {status === "unchanged" && <CheckCircle2 className="h-3 w-3" />}
      {labels[status] || status}
    </span>
  );
}

function EventBadge({ type }: { type: WatchEvent["change_type"] }) {
  const styles: Record<string, string> = {
    first_check: "bg-blue-50 text-blue-700 border-blue-200",
    changed: "bg-amber-50 text-amber-700 border-amber-200",
    unchanged: "bg-green-50 text-green-700 border-green-200",
    error: "bg-red-50 text-red-700 border-red-200",
  };
  return (
    <span className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold ${styles[type] || styles.changed}`}>
      {type.replace("_", " ")}
    </span>
  );
}
