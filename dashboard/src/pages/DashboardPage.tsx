import type { FamilyRelationship, SentMessagesPage } from "../types/api";

interface DashboardPageProps {
  relationship: FamilyRelationship | null;
  backendHealthy: boolean | null;
  sentPage: SentMessagesPage | null;
  loading: boolean;
  error: string | null;
  onNavigate: (page: "record" | "messages" | "settings" | "connection") => void;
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
      ? "Unavailable"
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
        <h1>Stay connected with {motherName}.</h1>
        <p>Send genuine voice notes and stay informed only with her permission.</p>
      </section>

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 14 }}>
          <div>
            <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 8 }}>
              <h2 style={{ fontFamily: "var(--font-serif)", margin: 0, fontSize: 20 }}>
                Family Connection
              </h2>
              <span className={badgeClass}>{connectionLabel}</span>
            </div>
            {loading ? (
              <p className="muted" style={{ margin: 0, fontSize: 14 }}>Checking connection…</p>
            ) : relationship ? (
              <p style={{ margin: 0, fontSize: 15 }}>
                Paired with <strong>{relationship.elderly_name}</strong>.
              </p>
            ) : (
              <p className="muted" style={{ margin: 0, fontSize: 14 }}>
                No active connection yet. Generate a QR invite to pair her phone.
              </p>
            )}
          </div>
          <div>
            <button
              className="btn btn-secondary"
              onClick={() => onNavigate("connection")}
            >
              {relationship ? "Manage connection" : "Set up QR pairing"}
            </button>
          </div>
        </div>

        <div className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 14 }}>
          <div>
            <h2 style={{ fontFamily: "var(--font-serif)", margin: "0 0 8px", fontSize: 20 }}>
              Voice Notes
            </h2>
            <p className="muted" style={{ margin: 0, fontSize: 14 }}>
              Your real recording is played as-is — never cloned or replaced.
            </p>
          </div>
          <div className="row-gap">
            <button
              className="btn btn-primary"
              onClick={() => onNavigate("record")}
              disabled={!relationship}
            >
              Record a voice note
            </button>
            <button
              className="btn btn-secondary"
              onClick={() => onNavigate("messages")}
            >
              Sent notes
            </button>
          </div>
        </div>
      </div>

      <section className="card">
        <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 14 }}>
          <h2 style={{ fontFamily: "var(--font-serif)", margin: 0, fontSize: 20 }}>
            Overview
          </h2>
          <button className="btn btn-secondary" onClick={onRefresh} disabled={loading}>
            Refresh
          </button>
        </div>

        <div className="grid-3">
          <div className="stat-card">
            <div className="stat-value">{sentPage ? sentPage.total : "—"}</div>
            <div className="stat-label">Sent</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{sentPage ? sentPage.unplayed_count : "—"}</div>
            <div className="stat-label">Waiting</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{sentPage ? sentPage.played_count : "—"}</div>
            <div className="stat-label">Played</div>
          </div>
        </div>
      </section>
    </div>
  );
}
