import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { setAuthToken } from "@/services/api";
import { Button } from "@/components/ui/button";

const OAUTH_NEXT_KEY = "clauseclear.oauth_next";

export function AuthCallbackPage() {
  const { refresh } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState("");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const token = params.get("token");
    const providerError = params.get("error");

    if (providerError || !token) {
      setError(providerError || "The sign-in link is missing its token.");
      return;
    }

    let cancelled = false;
    (async () => {
      setAuthToken(token);
      await refresh();
      if (cancelled) return;
      let next = "/";
      try {
        next = sessionStorage.getItem(OAUTH_NEXT_KEY) || "/";
        sessionStorage.removeItem(OAUTH_NEXT_KEY);
      } catch {
        // ignore storage failures
      }
      navigate(next, { replace: true });
    })();

    return () => {
      cancelled = true;
    };
  }, [navigate, refresh]);

  if (error) {
    return (
      <div className="max-w-md mx-auto py-16 text-center">
        <h1 className="text-2xl font-bold text-navy-900 mb-2">Sign-in failed</h1>
        <p className="text-gray-600 mb-6">{error}</p>
        <Link to="/login">
          <Button>Back to sign in</Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-md mx-auto py-16 text-center">
      <Loader2 className="w-8 h-8 mx-auto mb-4 animate-spin text-blue-600" />
      <h1 className="text-xl font-bold text-navy-900 mb-1">Signing you in…</h1>
      <p className="text-sm text-gray-500">Finishing the secure OAuth handshake.</p>
    </div>
  );
}
