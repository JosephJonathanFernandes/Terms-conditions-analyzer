import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Loader2, ShieldCheck } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/services/api";
import type { OAuthProvider } from "@/types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

type Mode = "login" | "register";

function safeNext(value: string | null): string {
  if (!value || !value.startsWith("/") || value.startsWith("//")) return "/";
  return value;
}

export function AuthPage() {
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const next = safeNext(searchParams.get("next"));
  const [mode, setMode] = useState<Mode>("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [username, setUsername] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [providers, setProviders] = useState<OAuthProvider[]>([]);

  useEffect(() => {
    api
      .providers()
      .then(setProviders)
      .catch(() => setProviders([]));
  }, []);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register(email, password, username.trim() || undefined);
      }
      navigate(next, { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  };

  const configuredProviders = providers.filter((provider) => provider.configured);

  return (
    <div className="max-w-md mx-auto py-10">
      <div className="bg-white rounded-2xl border border-gray-200 shadow-sm p-8">
        <div className="flex items-center gap-2 mb-6">
          <ShieldCheck className="h-7 w-7 text-blue-600" />
          <span className="text-lg font-bold text-navy-900">ClauseClear</span>
        </div>

        <h1 className="text-2xl font-bold text-navy-900">
          {mode === "login" ? "Welcome back" : "Create your account"}
        </h1>
        <p className="text-sm text-gray-500 mt-1 mb-6">
          {mode === "login"
            ? "Sign in to keep your analyses private and available across devices."
            : "Your analyses and documents stay tied to your account."}
        </p>

        <form onSubmit={submit} className="space-y-4">
          {mode === "register" && (
            <div>
              <label htmlFor="username" className="block text-sm font-medium text-gray-700 mb-1">
                Username <span className="text-gray-400">(optional)</span>
              </label>
              <Input
                id="username"
                autoComplete="username"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                placeholder="jane"
                maxLength={100}
              />
            </div>
          )}

          <div>
            <label htmlFor="email" className="block text-sm font-medium text-gray-700 mb-1">
              Email
            </label>
            <Input
              id="email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
            />
          </div>

          <div>
            <label htmlFor="password" className="block text-sm font-medium text-gray-700 mb-1">
              Password
            </label>
            <Input
              id="password"
              type="password"
              autoComplete={mode === "login" ? "current-password" : "new-password"}
              required
              minLength={mode === "register" ? 8 : undefined}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder={mode === "register" ? "At least 8 characters" : "••••••••"}
            />
          </div>

          {error && (
            <div role="alert" className="rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-sm text-red-700">
              {error}
            </div>
          )}

          <Button type="submit" className="w-full" disabled={submitting}>
            {submitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
            {mode === "login" ? "Sign in" : "Create account"}
          </Button>
        </form>

        {configuredProviders.length > 0 && (
          <div className="mt-6">
            <div className="relative text-center text-xs text-gray-400 mb-3">
              <span className="bg-white px-2 relative z-10">or continue with</span>
              <div className="absolute inset-x-0 top-1/2 border-t border-gray-200" />
            </div>
            <div className="grid grid-cols-2 gap-3">
              {configuredProviders.map((provider) => (
                <Button
                  key={provider.name}
                  type="button"
                  variant="outline"
                  className="capitalize"
                  onClick={() => {
                    try {
                      sessionStorage.setItem("clauseclear.oauth_next", next);
                    } catch {
                      // ignore storage failures
                    }
                    window.location.href = api.oauthUrl(provider.name);
                  }}
                >
                  {provider.name}
                </Button>
              ))}
            </div>
          </div>
        )}

        <p className="text-sm text-gray-600 mt-6 text-center">
          {mode === "login" ? "New to ClauseClear?" : "Already have an account?"}{" "}
          <button
            type="button"
            className="text-blue-600 font-medium hover:underline"
            onClick={() => {
              setMode(mode === "login" ? "register" : "login");
              setError("");
            }}
          >
            {mode === "login" ? "Create an account" : "Sign in"}
          </button>
        </p>

        <p className="text-center text-sm mt-3">
          <Link to="/" className="text-gray-500 hover:text-blue-600">
            Continue without an account
          </Link>
        </p>
      </div>
    </div>
  );
}
