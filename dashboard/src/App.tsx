import { useCallback, useEffect, useMemo, useState } from "react";
import { getDefaultConfig, SakhieWebClient } from "./services/apiClient";
import type {
  AuthTokenResponse,
  AuthUser,
  FamilyRelationship,
  SentMessagesPage
} from "./types/api";
import { AuthPage } from "./pages/AuthPage";
import { DashboardPage } from "./pages/DashboardPage";
import { RecordMessagePage } from "./pages/RecordMessagePage";
import { MessagesPage } from "./pages/MessagesPage";
import { ConversationsPage } from "./pages/ConversationsPage";
import { ActivityPage } from "./pages/ActivityPage";
import { PaymentsPage } from "./pages/PaymentsPage";
import { FamilyConnectionPage } from "./pages/FamilyConnectionPage";
import { SettingsPage } from "./pages/SettingsPage";

type Page =
  | "dashboard"
  | "connection"
  | "record"
  | "messages"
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
  const [accessToken, setAccessToken] = useState<string>(
    () => (typeof sessionStorage !== "undefined" ? sessionStorage.getItem(STORAGE_ACCESS) || "" : "")
  );
  const [refreshToken, setRefreshToken] = useState<string>(
    () => (typeof sessionStorage !== "undefined" ? sessionStorage.getItem(STORAGE_REFRESH) || "" : "")
  );
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [showAuthScreen, setShowAuthScreen] = useState(false);
  const [page, setPage] = useState<Page>("dashboard");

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
          // Try refresh once.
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

  return (
    <div className="app-shell">
      <header className="top-nav">
        <div className="top-nav-inner">
          <button className="brand" onClick={() => setPage("dashboard")}>
            <span className="brand-mark" aria-hidden="true">S</span>
            <span className="brand-name">Sakhie</span>
          </button>

          <nav className="nav-links" aria-label="Main navigation">
            <button
              className={`nav-btn ${page === "dashboard" ? "active" : ""}`}
              onClick={() => {
                setShowAuthScreen(false);
                setPage("dashboard");
              }}
            >
              Home
            </button>
            <button
              className={`nav-btn ${page === "connection" ? "active" : ""}`}
              onClick={() => {
                setShowAuthScreen(false);
                setPage("connection");
              }}
            >
              Connection
            </button>
            <button
              className={`nav-btn ${page === "record" ? "active" : ""}`}
              onClick={() => {
                setShowAuthScreen(false);
                setPage("record");
              }}
            >
              Record
            </button>
            <button
              className={`nav-btn ${page === "messages" ? "active" : ""}`}
              onClick={() => setPage("messages")}
            >
              Messages
            </button>
            <button
              className={`nav-btn ${page === "conversations" ? "active" : ""}`}
              onClick={() => setPage("conversations")}
            >
              Conversations
            </button>
            <button
              className={`nav-btn ${page === "activity" ? "active" : ""}`}
              onClick={() => setPage("activity")}
            >
              Activity
            </button>
            <button
              className={`nav-btn ${page === "payments" ? "active" : ""}`}
              onClick={() => setPage("payments")}
            >
              Payments{pendingPaymentsCount > 0 ? ` (${pendingPaymentsCount})` : ""}
            </button>
            <button
              className={`nav-btn ${page === "settings" ? "active" : ""}`}
              onClick={() => {
                setShowAuthScreen(false);
                setPage("settings");
              }}
            >
              Settings
            </button>
            {accessToken ? (
              <button
                className="nav-btn"
                onClick={() => void handleSignOut()}
              >
                Sign out
              </button>
            ) : (
              <button
                className="nav-btn"
                onClick={() => setShowAuthScreen(true)}
              >
                Sign in
              </button>
            )}
          </nav>
        </div>
      </header>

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
          <div className="alert alert-info">
            Sign in with your Sakhie account to invite your mother via QR code and
            access shared family features.{" "}
            <button
              className="btn btn-primary"
              style={{ padding: "4px 12px", fontSize: 13 }}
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
            onNavigate={setPage}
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
            onViewMessages={() => setPage("messages")}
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
              setPage("conversations");
            }}
          />
        )}

        {page === "payments" && (
          <PaymentsPage
            client={client}
            onOpenConversation={(sessionId) => {
              setSelectedConversationId(sessionId);
              setPage("conversations");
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
  );
}
