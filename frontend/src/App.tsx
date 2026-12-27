import React, { Suspense } from "react";
import { BrowserRouter, Routes, Route, Navigate, useLocation } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ErrorBoundary } from "react-error-boundary";
import type { FallbackProps } from "react-error-boundary";
import { Toaster } from "sonner";
import { Layout } from "@/components/layout/Navbar";
import { toast } from "@/components/ui/toast";
import { AuthProvider, useAuth } from "@/context/AuthContext";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 5, // 5 minutes
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

// Lazy-loaded pages for route-based code splitting
const LandingPage = React.lazy(
  () => import("@/pages/LandingPage").then((mod) => ({ default: mod.LandingPage }))
);
const AnalysisPage = React.lazy(
  () => import("@/pages/AnalysisPage").then((mod) => ({ default: mod.AnalysisPage }))
);
const ResultsDashboard = React.lazy(
  () => import("@/pages/ResultsDashboard").then((mod) => ({ default: mod.ResultsDashboard }))
);
const AskYourTermsPage = React.lazy(
  () => import("@/pages/AskYourTerms").then((mod) => ({ default: mod.AskYourTermsPage }))
);
const CompareDocuments = React.lazy(
  () => import("@/pages/CompareDocuments").then((mod) => ({ default: mod.CompareDocuments }))
);
const HistoryPage = React.lazy(
  () => import("@/pages/HistoryPage").then((mod) => ({ default: mod.HistoryPage }))
);
const DocumentsPage = React.lazy(
  () => import("@/pages/DocumentsPage").then((mod) => ({ default: mod.DocumentsPage }))
);
const ClauseDetail = React.lazy(
  () => import("@/pages/ClauseDetail").then((mod) => ({ default: mod.ClauseDetail }))
);
const AuthPage = React.lazy(
  () => import("@/pages/AuthPage").then((mod) => ({ default: mod.AuthPage }))
);
const AuthCallbackPage = React.lazy(
  () => import("@/pages/AuthCallbackPage").then((mod) => ({ default: mod.AuthCallbackPage }))
);
const SharedReportPage = React.lazy(
  () => import("@/pages/SharedReportPage").then((mod) => ({ default: mod.SharedReportPage }))
);
const WatchlistPage = React.lazy(
  () => import("@/pages/WatchlistPage").then((mod) => ({ default: mod.WatchlistPage }))
);
const VerifyReceiptPage = React.lazy(
  () => import("@/pages/VerifyReceiptPage").then((mod) => ({ default: mod.VerifyReceiptPage }))
);
const PreferencesPage = React.lazy(
  () => import("@/pages/PreferencesPage").then((mod) => ({ default: mod.PreferencesPage }))
);

function RequireAuth({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) return <LoadingFallback />;
  if (!user) {
    const next = `${location.pathname}${location.search}`;
    return <Navigate to={`/login?next=${encodeURIComponent(next)}`} replace />;
  }
  return <>{children}</>;
}

function ErrorFallback({ error, resetErrorBoundary }: FallbackProps) {
  const msg = error instanceof Error ? error.message : String(error);
  console.error("Error boundary caught:", msg);
  toast.error(msg);
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center">
        <h2 className="text-xl font-bold text-navy-900 mb-2">Something went wrong</h2>
        <p className="text-gray-600 mb-4">{msg}</p>
        <button onClick={resetErrorBoundary} className="btn-primary">
          Try again
        </button>
      </div>
    </div>
  );
}

function LoadingFallback() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
        <p className="text-gray-600 text-sm">Loading…</p>
      </div>
    </div>
  );
}

function AppWithProviders() {
  return (
    <QueryClientProvider client={queryClient}>
      <Toaster position="bottom-right" richColors closeButton />
      <AuthProvider>
        <BrowserRouter>
          <Layout>
            <Suspense fallback={<LoadingFallback />}>
              <Routes>
                <Route path="/" element={<LandingPage />} />
                <Route path="/login" element={<AuthPage />} />
                <Route path="/auth/callback" element={<AuthCallbackPage />} />
                <Route path="/share/:token" element={<SharedReportPage />} />
                <Route path="/analysis/:documentId" element={<AnalysisPage />} />
                <Route path="/results/:analysisId" element={<ResultsDashboard />} />
                <Route path="/qa/:analysisId" element={<AskYourTermsPage />} />
                <Route path="/compare" element={<CompareDocuments />} />
                <Route
                  path="/history"
                  element={
                    <RequireAuth>
                      <HistoryPage />
                    </RequireAuth>
                  }
                />
                <Route
                  path="/documents"
                  element={
                    <RequireAuth>
                      <DocumentsPage />
                    </RequireAuth>
                  }
                />
                <Route
                  path="/watchlist"
                  element={
                    <RequireAuth>
                      <WatchlistPage />
                    </RequireAuth>
                  }
                />
                <Route
                  path="/preferences"
                  element={
                    <RequireAuth>
                      <PreferencesPage />
                    </RequireAuth>
                  }
                />
                <Route path="/clause/:clauseId" element={<ClauseDetail />} />
                <Route path="/verify" element={<VerifyReceiptPage />} />
              </Routes>
            </Suspense>
          </Layout>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default function App() {
  return (
    <ErrorBoundary FallbackComponent={ErrorFallback}>
      <AppWithProviders />
    </ErrorBoundary>
  );
}