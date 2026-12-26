import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  Bell,
  Home,
  LogIn,
  LogOut,
  MessageSquareText,
  Mic,
  PhoneCall,
  PlayCircle,
  QrCode,
  Settings,
  ShieldAlert,
  Volume2
} from "lucide-react";
import { getDefaultConfig, SakhieWebClient } from "./services/apiClient";
import type {
  AuthTokenResponse,
  AuthUser,
  FamilyRelationship,
  SentMessagesPage
} from "./types/api";
import { LandingPage } from "./pages/LandingPage";
import { AuthPage } from "./pages/AuthPage";
import { DashboardPage } from "./pages/DashboardPage";
import { RecordMessagePage } from "./pages/RecordMessagePage";
import { MessagesPage } from "./pages/MessagesPage";
import { ConversationsPage } from "./pages/ConversationsPage";
import { ActivityPage } from "./pages/ActivityPage";
import { PaymentsPage } from "./pages/PaymentsPage";
import { RemindersPage } from "./pages/RemindersPage";
import { SafetyPage } from "./pages/SafetyPage";
import { DemoPage } from "./pages/DemoPage";
import { FamilyConnectionPage } from "./pages/FamilyConnectionPage";
import { SettingsPage } from "./pages/SettingsPage";

type Page =
  | "landing"
  | "demo"
  | "dashboard"
  | "connection"
  | "record"
  | "messages"
  | "reminders"
  | "safety"
  | "conversations"
  | "activity"
  | "payments"
  | "settings";

const STORAGE_ACCESS = "sakhie_access_token";
const STORAGE_REFRESH = "sakhie_refresh_token";

export function App() {
  const defaults = useMemo(() => getDefaultConfig(), []);
  const [baseUrl, setBaseUrl] = useState(defaults.baseUrl);
  const [userId, setUserId] = useState(defaults.userId || "");
  const [accessToken, setAccessToken] = useState<string>(() =>
    typeof sessionStorage !== "undefined" ? sessionStorage.getItem(STORAGE_ACCESS) || "" : ""
  );
  const [refreshToken, setRefreshToken] = useState<string>(() =>
    typeof sessionStorage !== "undefined" ? sessionStorage.getItem(STORAGE_REFRESH) || "" : ""
  );
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [showAuthScreen, setShowAuthScreen] = useState(false);
  const [page, setPage] = useState<Page>(() => {
    if (typeof window !== "undefined" && window.location.pathname === "/demo") {
      return "demo";
    }
    return accessToken || (defaults.userId || "").trim() ? "dashboard" : "landing";
  });

  const [backendHealthy, setBackendHealthy] = useState<boolean | null>(null);
  const [relationships, setRelationships] = useState<FamilyRelationship[]>([]);
  const [sentPage, setSentPage] = useState<SentMessagesPage | null>(null);
  const [pendingPaymentsCount, setPendingPaymentsCount] = useState<number>(0);
  const [selectedConversationId, setSelectedConversationId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const client = useMemo(
    () => new SakhieWebClient({ baseUrl, userId, accessToken }),
    [baseUrl, userId, accessToken]
  );

  const handleAuthenticated = useCallback((tokens: AuthTokenResponse) => {
    setAccessToken(tokens.access_token);
    setRefreshToken(tokens.refresh_token);
    setAuthUser(tokens.user);
    setShowAuthScreen(false);
    setPage("connection");
    if (typeof sessionStorage !== "undefined") {
      sessionStorage.setItem(STORAGE_ACCESS, tokens.access_token);
      sessionStorage.setItem(STORAGE_REFRESH, tokens.refresh_token);
    }
  }, []);

  const handleSignOut = useCallback(async () => {
    await client.logout(refreshToken);
    setAccessToken("");
    setRefreshToken("");
    setAuthUser(null);
    setRelationships([]);
    setSentPage(null);
    setPendingPaymentsCount(0);
    setPage("landing");
    if (typeof sessionStorage !== "undefined") {
      sessionStorage.removeItem(STORAGE_ACCESS);
      sessionStorage.removeItem(STORAGE_REFRESH);
    }
  }, [client, refreshToken]);

  const primaryRelationship = relationships[0] || null;

  const refreshData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const health = await client.checkHealth();
      setBackendHealthy(health.status === "ok");

      if (!accessToken && !userId.trim()) {
        setRelationships([]);
        setSentPage(null);
        return;
      }

      if (accessToken && !authUser) {
        try {
          const me = await client.me();
          setAuthUser(me);
        } catch {
          if (refreshToken) {
            try {
              const refreshed = await client.refresh(refreshToken);
              handleAuthenticated(refreshed);
              return;
            } catch {
              await handleSignOut();
              return;
            }
          }
        }
      }

      const [rels, sent, payments] = await Promise.all([
        client.listRelationships(),
        client.listSentMessages(),
        client.listPaymentRequests(1, 0, "pending_review").catch(() => null)
      ]);
      setRelationships(rels);
      setSentPage(sent);
      setPendingPaymentsCount(payments?.pending_count ?? 0);
    } catch (err) {
      setBackendHealthy(false);
      setError(
        err instanceof Error ? err.message : "Could not reach the Sakhie backend."
      );
    } finally {
      setLoading(false);
    }
  }, [client, userId, accessToken, authUser, refreshToken, handleAuthenticated, handleSignOut]);

  useEffect(() => {
    void refreshData();
  }, [refreshData]);

  // Near-real-time gentle background refresh (30s) when authenticated.
  useEffect(() => {
    if (!accessToken && !userId.trim()) return;
    if (page === "landing" || page === "demo") return;
    const id = window.setInterval(() => {
      void refreshData();
    }, 30000);
    return () => window.clearInterval(id);
  }, [accessToken, userId, page, refreshData]);

  const go = (next: Page) => {
    setShowAuthScreen(false);
    setPage(next);
  };

  // Dark "night at home" Landing Page
  if (page === "landing" && !showAuthScreen) {
    return (
      <LandingPage
        onStartSetup={() => setShowAuthScreen(true)}
        onOpenDashboard={() => setPage("dashboard")}
      />
    );
  }

  // Light, quiet Dashboard shell with left sidebar (desktop) & bottom bar (mobile)
  return (
    <div className="dash-shell">
      <aside className="dash-sidebar" aria-label="Primary navigation">
        <button className="brand" onClick={() => go("landing")}>
          <span className="brand-mark" aria-hidden="true">S</span>
          <span className="brand-name">Sakhie</span>
        </button>

        <nav className="sidebar-nav">
          <button
            className={`nav-btn ${page === "dashboard" && !showAuthScreen ? "active" : ""}`}
            onClick={() => go("dashboard")}
          >
            <Home size={18} aria-hidden="true" />
            Today
          </button>
          <button
            className={`nav-btn ${page === "connection" && !showAuthScreen ? "active" : ""}`}
            onClick={() => go("connection")}
          >
            <QrCode size={18} aria-hidden="true" />
            Connection
          </button>
          <button
            className={`nav-btn ${page === "record" && !showAuthScreen ? "active" : ""}`}
            onClick={() => go("record")}
          >
            <Mic size={18} aria-hidden="true" />
            Record
          </button>
          <button
            className={`nav-btn ${page === "messages" && !showAuthScreen ? "active" : ""}`}
            onClick={() => go("messages")}
          >
            <Volume2 size={18} aria-hidden="true" />
            Voice Notes
          </button>
          <button
            className={`nav-btn ${page === "reminders" && !showAuthScreen ? "active" : ""}`}
            onClick={() => go("reminders")}
          >
            <Bell size={18} aria-hidden="true" />
            Reminders
          </button>
          <button
            className={`nav-btn ${page === "safety" && !showAuthScreen ? "active" : ""}`}
            onClick={() => go("safety")}
          >
            <PhoneCall size={18} aria-hidden="true" />
            Safety
          </button>
          <button
            className={`nav-btn ${page === "demo" && !showAuthScreen ? "active" : ""}`}
            onClick={() => go("demo")}
          >
            <PlayCircle size={18} aria-hidden="true" />
            Demo
          </button>
          <button
            className={`nav-btn ${page === "conversations" && !showAuthScreen ? "active" : ""}`}
            onClick={() => go("conversations")}
          >
            <MessageSquareText size={18} aria-hidden="true" />
            Chats
          </button>
          <button
            className={`nav-btn ${page === "activity" && !showAuthScreen ? "active" : ""}`}
            onClick={() => go("activity")}
          >
            <Activity size={18} aria-hidden="true" />
            Activity
          </button>
          <button
            className={`nav-btn ${page === "payments" && !showAuthScreen ? "active" : ""}`}
            onClick={() => go("payments")}
          >
            <ShieldAlert size={18} aria-hidden="true" />
            Payments
            {pendingPaymentsCount > 0 && (
              <span className="nav-pill-count">{pendingPaymentsCount}</span>
            )}
          </button>
          <button
            className={`nav-btn ${page === "settings" && !showAuthScreen ? "active" : ""}`}
            onClick={() => go("settings")}
          >
            <Settings size={18} aria-hidden="true" />
            Settings
          </button>
        </nav>

        <div>
          {accessToken ? (
            <button className="nav-btn" onClick={() => void handleSignOut()}>
              <LogOut size={18} aria-hidden="true" />
              Sign out
            </button>
          ) : (
            <button className="nav-btn" onClick={() => setShowAuthScreen(true)}>
              <LogIn size={18} aria-hidden="true" />
              Sign in
            </button>
          )}
        </div>
      </aside>

      <div className="dash-main">
        <main className="main-content">
          {showAuthScreen ? (
            <AuthPage
              baseUrl={baseUrl}
              onAuthenticated={handleAuthenticated}
              onUseDevMode={() => {
                setShowAuthScreen(false);
                setPage("settings");
              }}
            />
          ) : (
            <>
              {!accessToken && !userId.trim() && page !== "settings" && (
                <div className="alert alert-info row-gap" style={{ justifyContent: "space-between" }}>
                  <span>
                    Sign in with your Sakhie account to invite your mother via QR code and access shared family features.
                  </span>
                  <button
                    className="btn btn-primary"
                    style={{ padding: "6px 14px", fontSize: 13 }}
                    onClick={() => setShowAuthScreen(true)}
                  >
                    Sign in
                  </button>
                </div>
              )}

              {page === "dashboard" && (
                <DashboardPage
                  relationship={primaryRelationship}
                  backendHealthy={backendHealthy}
                  sentPage={sentPage}
                  loading={loading}
                  error={error}
                  onNavigate={(target) => go(target)}
                  onRefresh={() => void refreshData()}
                />
              )}

              {page === "connection" && (
                <FamilyConnectionPage
                  client={client}
                  isAuthenticated={Boolean(accessToken)}
                  onRequireSignIn={() => setShowAuthScreen(true)}
                />
              )}

              {page === "record" && (
                <RecordMessagePage
                  client={client}
                  relationship={primaryRelationship}
                  onMessageSent={() => void refreshData()}
                  onViewMessages={() => go("messages")}
                />
              )}

              {page === "messages" && (
                <MessagesPage
                  client={client}
                  sentPage={sentPage}
                  loading={loading}
                  error={error}
                  onRefresh={() => void refreshData()}
                />
              )}

              {page === "reminders" && (
                <RemindersPage client={client} relationship={primaryRelationship} />
              )}

              {page === "safety" && (
                <SafetyPage client={client} relationship={primaryRelationship} />
              )}

              {page === "demo" && (
                <DemoPage onExitDemo={() => go("dashboard")} />
              )}

              {page === "conversations" && (
                <ConversationsPage
                  client={client}
                  initialSessionId={selectedConversationId}
                  onClearInitialSession={() => setSelectedConversationId(null)}
                />
              )}

              {page === "activity" && (
                <ActivityPage
                  client={client}
                  onOpenConversation={(sessionId) => {
                    setSelectedConversationId(sessionId);
                    go("conversations");
                  }}
                />
              )}

              {page === "payments" && (
                <PaymentsPage
                  client={client}
                  onOpenConversation={(sessionId) => {
                    setSelectedConversationId(sessionId);
                    go("conversations");
                  }}
                  onUpdated={() => void refreshData()}
                />
              )}

              {page === "settings" && (
                <SettingsPage
                  client={client}
                  userId={userId}
                  baseUrl={baseUrl}
                  onUpdateDevIdentity={(nextUser, nextUrl) => {
                    setUserId(nextUser);
                    setBaseUrl(nextUrl);
                  }}
                />
              )}
            </>
          )}
        </main>

        <footer className="site-footer">
          Sakhie — Bringing a mother&apos;s world closer to her son, even when miles apart.
        </footer>
      </div>

      {/* Mobile bottom bar (360px friendly) */}
      <nav className="bottom-nav" aria-label="Mobile navigation">
        <button
          className={`bottom-nav-btn ${page === "dashboard" ? "active" : ""}`}
          onClick={() => go("dashboard")}
        >
          <Home size={18} aria-hidden="true" />
          Today
        </button>
        <button
          className={`bottom-nav-btn ${page === "conversations" ? "active" : ""}`}
          onClick={() => go("conversations")}
        >
          <MessageSquareText size={18} aria-hidden="true" />
          Chats
        </button>
        <button
          className={`bottom-nav-btn ${page === "record" ? "active" : ""}`}
          onClick={() => go("record")}
        >
          <Mic size={18} aria-hidden="true" />
          Notes
        </button>
        <button
          className={`bottom-nav-btn ${page === "payments" ? "active" : ""}`}
          onClick={() => go("payments")}
        >
          <ShieldAlert size={18} aria-hidden="true" />
          Payments
        </button>
        <button
          className={`bottom-nav-btn ${page === "connection" ? "active" : ""}`}
          onClick={() => go("connection")}
        >
          <QrCode size={18} aria-hidden="true" />
          Family
        </button>
      </nav>
    </div>
  );
}
