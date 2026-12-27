import { Link, NavLink, useNavigate } from "react-router-dom";
import { ShieldCheck, Menu, X, ChevronRight, LogOut, UserRound } from "lucide-react";
import { useEffect, useState, type PropsWithChildren } from "react";
import { LanguageSelector } from "@/components/ui/LanguageSelector";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/services/api";

const navItems = [
  { label: "Analyze", href: "/" },
  { label: "Compare", href: "/compare" },
  { label: "Watchlist", href: "/watchlist" },
  { label: "History", href: "/history" },
  { label: "Documents", href: "/documents" },
];

export function Navbar() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [unreadWatches, setUnreadWatches] = useState(0);
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    const refresh = async () => {
      try {
        const { count } = await api.unreadWatchCount();
        if (!cancelled) setUnreadWatches(count);
      } catch {
        // Signed-out or transient failure: keep the last known count.
      }
    };
    void refresh();
    const timer = window.setInterval(refresh, 60_000);
    const onWatchEvents = () => void refresh();
    window.addEventListener("clauseclear:watch-events", onWatchEvents);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
      window.removeEventListener("clauseclear:watch-events", onWatchEvents);
    };
  }, [user]);

  const watchBadge = user ? unreadWatches : 0;
  const visibleNavItems = user
    ? [...navItems, { label: "Preferences", href: "/preferences" }]
    : navItems;

  const handleLogout = async () => {
    setMobileMenuOpen(false);
    navigate("/", { replace: true });
    await logout();
  };

  return (
    <nav className="sticky top-0 z-50 bg-white/95 backdrop-blur-md border-b border-gray-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-6 w-6 text-blue-600" />
            <span className="text-xl font-bold text-navy-900 tracking-tight">ClauseClear</span>
            <LanguageSelector />
          </div>

          <div className="hidden md:flex items-center gap-6">
            {visibleNavItems.map((item) => (
              <NavLink
                key={item.label}
                to={item.href}
                className={({ isActive }) =>
                  cn(
                    "text-sm font-medium transition-colors",
                    isActive
                      ? "text-blue-600"
                      : "text-gray-600 hover:text-blue-600",
                  )
                }
              >
                <NavLabel
                  label={item.label}
                  count={item.label === "Watchlist" ? watchBadge : 0}
                />
              </NavLink>
            ))}
          </div>

          <div className="flex items-center gap-3">
            {user ? (
              <div className="hidden md:flex items-center gap-2">
                <span className="flex items-center gap-1.5 text-sm text-gray-600 max-w-[180px] truncate">
                  <UserRound className="w-4 h-4 text-gray-400" />
                  {user.username || user.email}
                </span>
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-1 px-3 py-1.5 text-sm font-medium text-gray-600 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
                >
                  <LogOut className="w-4 h-4" />
                  Sign out
                </button>
              </div>
            ) : (
              <Link
                to="/login"
                className="hidden md:inline-flex px-3.5 py-1.5 text-sm font-medium text-gray-700 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
              >
                Sign in
              </Link>
            )}
            <Link to="/" className="px-3.5 py-1.5 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors">
              New Analysis
            </Link>
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="md:hidden p-2 text-gray-600 hover:text-blue-600"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
          </div>
        </div>
      </div>

      {/* Mobile drawer backdrop */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm" onClick={() => setMobileMenuOpen(false)} />
      )}
      {/* Mobile drawer panel */}
      <div
        className={cn(
          "fixed inset-y-0 left-0 z-50 w-72 bg-white border-r border-gray-200 transform transition-transform duration-300",
          mobileMenuOpen ? "translate-x-0" : "-translate-x-full",
        )}
      >
        <div className="flex items-center justify-between h-16 px-4 border-b border-gray-200">
          <span className="font-bold text-navy-900">ClauseClear</span>
          <button
            onClick={() => setMobileMenuOpen(false)}
            className="p-2 text-gray-600 hover:text-gray-900"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="py-4 space-y-1">
          {visibleNavItems.map((item) => (
            <NavLink
              key={item.label}
              to={item.href}
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 px-4 py-3 text-sm font-medium transition-colors border-r-2",
                  isActive
                    ? "border-blue-600 bg-blue-50 text-blue-600"
                    : "border-transparent text-gray-600 hover:bg-gray-50 hover:text-blue-600",
                )
              }
            >
              <ChevronRight className="w-4 h-4 text-gray-400" />
              <NavLabel
                label={item.label}
                count={item.label === "Watchlist" ? watchBadge : 0}
              />
            </NavLink>
          ))}
        </div>
        <div className="p-4 border-t border-gray-200 space-y-3">
          {user ? (
            <>
              <div className="flex items-center gap-2 text-sm text-gray-600 px-1">
                <UserRound className="w-4 h-4 text-gray-400" />
                <span className="truncate">{user.username || user.email}</span>
              </div>
              <button
                onClick={handleLogout}
                className="flex w-full items-center justify-center gap-2 px-4 py-3 text-sm font-medium text-gray-700 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
              >
                <LogOut className="w-4 h-4" />
                Sign out
              </button>
            </>
          ) : (
            <Link
              to="/login"
              onClick={() => setMobileMenuOpen(false)}
              className="block w-full px-4 py-3 text-sm font-medium text-gray-700 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors text-center"
            >
              Sign in
            </Link>
          )}
          <Link to="/" className="w-full px-4 py-3 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors text-center">
            New Analysis
          </Link>
        </div>
      </div>
    </nav>
  );
}

export function Layout({ children }: PropsWithChildren) {
  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {children}
      </main>
      <footer className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-8 pt-2 text-xs text-gray-500">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-gray-200 pt-4">
          <span>ClauseClear — rule-based explanations, not legal advice.</span>
          <Link to="/verify" className="font-medium text-blue-600 hover:underline">
            Verify a Terms Receipt
          </Link>
        </div>
      </footer>
    </div>
  );
}

function NavLabel({ label, count }: { label: string; count: number }) {
  return (
    <span className="inline-flex items-center gap-1.5">
      {label}
      {count > 0 && (
        <span className="rounded-full bg-blue-600 px-1.5 py-0.5 text-[10px] font-bold leading-none text-white">
          {count > 9 ? "9+" : count}
        </span>
      )}
    </span>
  );
}

function cn(...classes: (string | boolean | undefined | null)[]) {
  return classes.filter(Boolean).join(" ");
}
