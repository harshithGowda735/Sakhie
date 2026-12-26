import { useCallback, useEffect, useMemo, useState } from "react";
import { getDefaultConfig, SakhieWebClient } from "./services/apiClient";
import type { FamilyRelationship, SentMessagesPage } from "./types/api";
import { DashboardPage } from "./pages/DashboardPage";
import { RecordMessagePage } from "./pages/RecordMessagePage";
import { MessagesPage } from "./pages/MessagesPage";
import { ConversationsPage } from "./pages/ConversationsPage";
import { ActivityPage } from "./pages/ActivityPage";
import { PaymentsPage } from "./pages/PaymentsPage";
import { SettingsPage } from "./pages/SettingsPage";

type Page =
  | "dashboard"
  | "record"
  | "messages"
  | "conversations"
  | "activity"
  | "payments"
  | "settings";

export function App() {
  const defaults = useMemo(() => getDefaultConfig(), []);
  const [baseUrl, setBaseUrl] = useState(defaults.baseUrl);
  const [userId, setUserId] = useState(defaults.userId || "");
  const [page, setPage] = useState<Page>("dashboard");

  const [backendHealthy, setBackendHealthy] = useState<boolean | null>(null);
  const [relationships, setRelationships] = useState<FamilyRelationship[]>([]);
  const [sentPage, setSentPage] = useState<SentMessagesPage | null>(null);
  const [pendingPaymentsCount, setPendingPaymentsCount] = useState<number>(0);
  const [selectedConversationId, setSelectedConversationId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const client = useMemo(
    () => new SakhieWebClient({ baseUrl, userId }),
    [baseUrl, userId]
  );

  const primaryRelationship = relationships[0] || null;

  const refreshData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const health = await client.checkHealth();
      setBackendHealthy(health.status === "ok");

      if (!userId.trim()) {
        setRelationships([]);
        setSentPage(null);
        return;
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
  }, [client, userId]);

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
              onClick={() => setPage("dashboard")}
            >
              Home
            </button>
            <button
              className={`nav-btn ${page === "record" ? "active" : ""}`}
              onClick={() => setPage("record")}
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
              onClick={() => setPage("settings")}
            >
              Settings
            </button>
          </nav>
        </div>
      </header>

      <main className="main-content">
        {!userId.trim() && page !== "settings" && (
          <div className="alert alert-info">
            No development user ID is configured. Open{" "}
            <button
              className="btn btn-secondary"
              style={{ padding: "4px 10px", fontSize: 13 }}
              onClick={() => setPage("settings")}
            >
              Settings
            </button>{" "}
            to enter your development <code>X-User-Id</code> (Stage 7 replaces this with real
            sign-in and QR pairing).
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
      </main>

      <footer className="site-footer">
        Sakhie — Bringing a mother&apos;s world closer to her son, even when miles apart.
      </footer>
    </div>
  );
}
