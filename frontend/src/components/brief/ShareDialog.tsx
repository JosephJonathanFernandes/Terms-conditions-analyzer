import { useEffect, useState } from "react";
import { Code2, Copy, Link2, Trash2 } from "lucide-react";
import type { ShareLink } from "@/types";
import { api } from "@/services/api";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { toast } from "@/components/ui/toast";

interface Props {
  analysisId: number;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function ShareDialog({ analysisId, open, onOpenChange }: Props) {
  const [shares, setShares] = useState<ShareLink[]>([]);
  const [expires, setExpires] = useState("30");
  const [loading, setLoading] = useState(false);
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    if (open) void loadShares();
  }, [open, analysisId]);

  const loadShares = async () => {
    setLoading(true);
    try {
      setShares(await api.listShares(analysisId));
    } catch (err: any) {
      // 401 means the visitor is not signed in; keep the dialog friendly.
      if (err?.status !== 401) toast.error(err.message || "Could not load share links");
    } finally {
      setLoading(false);
    }
  };

  const create = async () => {
    setCreating(true);
    try {
      const share = await api.createShare(analysisId, Number(expires));
      setShares((current) => [share, ...current]);
      try {
        await navigator.clipboard.writeText(share.url);
        toast.success("Share link created and copied");
      } catch {
        toast.success("Share link created");
      }
    } catch (err: any) {
      if (err?.status === 401) {
        toast.error("Sign in to create a share link");
      } else {
        toast.error(err.message || "Could not create a share link");
      }
    } finally {
      setCreating(false);
    }
  };

  const revoke = async (token: string) => {
    try {
      await api.revokeShare(token);
      setShares((current) =>
        current.map((share) =>
          share.token === token ? { ...share, revoked_at: new Date().toISOString() } : share
        )
      );
      toast.success("Share link revoked");
    } catch (err: any) {
      toast.error(err.message || "Could not revoke the link");
    }
  };

  const copyBadge = async (share: ShareLink) => {
    const badgeUrl = api.shareBadgeUrl(share.token);
    const markdown = `[![ClauseClear grade](${badgeUrl})](${share.url})`;
    try {
      await navigator.clipboard.writeText(markdown);
      toast.success("Markdown badge copied");
    } catch {
      toast.error("Could not copy the badge embed");
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <h3 className="flex items-center gap-2 text-lg font-bold text-navy-900">
        <Link2 className="h-5 w-5 text-blue-600" /> Share this Decision Brief
      </h3>
      <p className="mt-1 text-sm text-gray-600">
        Anyone with the link can read a read-only version of the brief. Links can be
        revoked at any time and do not expose your account. You can also embed the
        grade badge in a README, article, or policy page.
      </p>

      <div className="mt-4 flex items-end gap-2">
        <div className="flex-1">
          <label className="mb-1 block text-sm font-medium text-gray-700">Link expires</label>
          <select className="input" value={expires} onChange={(e) => setExpires(e.target.value)}>
            <option value="7">In 7 days</option>
            <option value="30">In 30 days</option>
            <option value="90">In 90 days</option>
            <option value="365">In 1 year</option>
          </select>
        </div>
        <Button onClick={create} disabled={creating}>
          {creating ? "Creating…" : "Create link"}
        </Button>
      </div>

      <div className="mt-5 space-y-2">
        {loading ? (
          <p className="text-sm text-gray-500">Loading links…</p>
        ) : shares.length === 0 ? (
          <p className="rounded-lg border border-dashed border-gray-300 p-4 text-sm text-gray-500">
            No share links yet. Create one to send this brief to a friend, journalist,
            or advisor.
          </p>
        ) : (
          shares.map((share) => {
            const revoked = Boolean(share.revoked_at);
            return (
              <div key={share.id} className={`rounded-lg border p-3 ${revoked ? "border-gray-200 bg-gray-50 opacity-70" : "border-gray-200"}`}>
                <div className="flex items-center justify-between gap-2">
                  <code className="truncate text-xs text-gray-700">{share.url}</code>
                  <div className="flex shrink-0 gap-1">
                    {!revoked && (
                      <button
                        onClick={() => {
                          navigator.clipboard.writeText(share.url);
                          toast.success("Link copied");
                        }}
                        className="rounded p-1.5 text-gray-500 hover:bg-gray-100 hover:text-blue-600"
                        aria-label="Copy share link"
                      >
                        <Copy className="h-4 w-4" />
                      </button>
                    )}
                    {!revoked && (
                      <button
                        onClick={() => revoke(share.token)}
                        className="rounded p-1.5 text-gray-500 hover:bg-red-50 hover:text-red-600"
                        aria-label="Revoke share link"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    )}
                  </div>
                </div>
                <p className="mt-1 text-[11px] text-gray-500">
                  {revoked
                    ? "Revoked"
                    : `Expires ${share.expires_at ? new Date(share.expires_at).toLocaleDateString() : "never"} • ${share.view_count} view(s)`}
                </p>
                {!revoked && (
                  <div className="mt-2 flex flex-wrap items-center justify-between gap-2 rounded-md border border-gray-100 bg-gray-50 p-2">
                    <img
                      src={api.shareBadgeUrl(share.token)}
                      alt="ClauseClear grade badge"
                      className="h-9 w-auto"
                    />
                    <button
                      type="button"
                      onClick={() => copyBadge(share)}
                      className="inline-flex items-center gap-1.5 rounded-md border border-gray-200 bg-white px-2.5 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-100 hover:text-blue-600"
                    >
                      <Code2 className="h-3.5 w-3.5" /> Copy badge embed
                    </button>
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </Dialog>
  );
}
