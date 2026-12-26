import type { FamilyRelationship, SentMessagesPage } from "../types/api";
import { formatDuration } from "../services/wavRecorder";

interface DashboardPageProps {
  relationship: FamilyRelationship | null;
  backendHealthy: boolean | null;
  sentPage: SentMessagesPage | null;
  loading: boolean;
  error: string | null;
  onNavigate: (page: "record" | "messages" | "settings") => void;
  onRefresh: () => void;
}

export function DashboardPage({
  relationship,
  backendHealthy,
  sentPage,
  loading,
  error,
  onNavigate,
  onRefresh
}: DashboardPageProps) {
  const connectionLabel =
    backendHealthy === false
      ? "Connection unavailable"
      : relationship
        ? "Connected"
        : "Not linked";

  const badgeClass =
    backendHealthy === false
      ? "badge badge-danger"
      : relationship
        ? "badge badge-sage"
        : "badge badge-muted";

  const motherName = relationship?.elderly_name || "Amma";

  return (
    <div>
      <section className="hero-greeting">
        <h1>Good morning. Stay connected with {motherName}.</h1>
        <p>
          Record a short message in your own voice so she can hear you whenever she misses you.
        </p>
      </section>

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 12 }}>
            <h2 style={{ fontFamily: "var(--font-serif)", margin: 0, fontSize: 21 }}>
              Mother Connection
            </h2>
            <span className={badgeClass}>{connectionLabel}</span>
          </div>
          {loading ? (
            <p className="muted">Checking your family connection…</p>
          ) : relationship ? (
            <>
              <p style={{ margin: "0 0 6px", fontSize: 16, fontWeight: 600 }}>
                {relationship.elderly_name}
              </p>
              <p className="muted" style={{ margin: 0, fontSize: 14 }}>
                Linked relationship: {relationship.relationship_label}. Actual live presence is
                not tracked—messages wait safely for her to open Sakhie.
              </p>
            </>
          ) : (
            <p className="muted" style={{ margin: 0, fontSize: 14 }}>
              No linked mother relationship found for this user yet. QR-based family pairing
              arrives in Stage 7.
            </p>
          )}
        </div>

        <div className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
          <div>
            <h2 style={{ fontFamily: "var(--font-serif)", margin: "0 0 8px", fontSize: 21 }}>
              Send Your Voice
            </h2>
            <p className="muted" style={{ margin: "0 0 18px", fontSize: 14 }}>
              Your real recording is preserved as-is—Sakhie never clones or replaces your voice.
            </p>
          </div>
          <div className="row-gap">
            <button
              className="btn btn-primary btn-lg"
              onClick={() => onNavigate("record")}
              disabled={!relationship}
            >
              Record a Voice Message
            </button>
          </div>
        </div>
      </div>

      <section className="card" style={{ marginBottom: 20 }}>
        <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 16 }}>
          <h2 style={{ fontFamily: "var(--font-serif)", margin: 0, fontSize: 21 }}>
            Voice Message Overview
          </h2>
          <button className="btn btn-secondary" onClick={onRefresh} disabled={loading}>
            Refresh
          </button>
        </div>

        <div className="grid-3">
          <div className="stat-card">
            <div className="stat-value">{sentPage ? sentPage.total : "—"}</div>
            <div className="stat-label">Total messages sent</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{sentPage ? sentPage.unplayed_count : "—"}</div>
            <div className="stat-label">Waiting to be heard</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{sentPage ? sentPage.played_count : "—"}</div>
            <div className="stat-label">Played by {motherName}</div>
          </div>
        </div>
      </section>

      {sentPage && sentPage.items.length > 0 && (
        <section className="card">
          <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 14 }}>
            <h2 style={{ fontFamily: "var(--font-serif)", margin: 0, fontSize: 21 }}>
              Recent Activity
            </h2>
            <button className="btn btn-secondary" onClick={() => onNavigate("messages")}>
              View all messages
            </button>
          </div>
          <div className="message-list">
            {sentPage.items.slice(0, 3).map((m) => (
              <div key={m.id} className="message-row">
                <div>
                  <div style={{ fontWeight: 600 }}>
                    {new Date(m.created_at).toLocaleString()}
                  </div>
                  <div className="muted" style={{ fontSize: 13 }}>
                    Duration: {m.duration_seconds ? formatDuration(m.duration_seconds) : "—"}
                  </div>
                </div>
                <span
                  className={
                    m.status === "played"
                      ? "badge badge-sage"
                      : m.status === "delivered"
                        ? "badge badge-honey"
                        : "badge badge-muted"
                  }
                >
                  {m.status === "played"
                    ? "Played"
                    : m.status === "delivered"
                      ? "Available on phone"
                      : "Uploaded"}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
