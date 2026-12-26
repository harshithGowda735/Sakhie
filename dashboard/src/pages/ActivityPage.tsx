import { useCallback, useEffect, useState } from "react";
import type { SakhieWebClient } from "../services/apiClient";
import type {
  ActivityStatus,
  FamilyActivityPage,
  TravelActionListResponse
} from "../types/api";

interface Props {
  client: SakhieWebClient;
  onOpenConversation: (sessionId: string) => void;
}

function statusBadgeClass(status: ActivityStatus): string {
  if (status === "completed") return "badge-sage";
  if (status === "awaiting_approval" || status === "requested") return "badge-honey";
  if (status === "failed" || status === "rejected") return "badge-danger";
  return "badge-muted";
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
}

export function ActivityPage({ client, onOpenConversation }: Props) {
  const [page, setPage] = useState<FamilyActivityPage | null>(null);
  const [travelPage, setTravelPage] = useState<TravelActionListResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [data, travels] = await Promise.all([
        client.listActivity(),
        client.listFamilyTravelActions().catch(() => null)
      ]);
      setPage(data);
      setTravelPage(travels);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not load family activity."
      );
    } finally {
      setLoading(false);
    }
  }, [client]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div>
      <div className="hero-greeting">
        <h1>Family Activity Timeline</h1>
        <p>
          Track actions requested or completed across conversations, voice messages, and
          safety reviews.
        </p>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 16 }}>
          <h2 style={{ margin: 0, fontFamily: "var(--font-serif)" }}>Timeline</h2>
          <button className="btn btn-secondary" onClick={() => void load()}>
            Refresh
          </button>
        </div>

        {loading ? (
          <p className="muted">Loading activity...</p>
        ) : !page || page.items.length === 0 ? (
          <p className="muted">No activity events recorded yet.</p>
        ) : (
          <div className="message-list">
            {page.items.map((item) => (
              <div key={item.id} className="message-row">
                <div style={{ flex: 1, minWidth: 240 }}>
                  <div className="row-gap" style={{ marginBottom: 6 }}>
                    <span className={`badge ${statusBadgeClass(item.status)}`}>
                      {item.status.replace(/_/g, " ")}
                    </span>
                    <span className="badge badge-muted">Source: {item.source}</span>
                    <span className="muted" style={{ fontSize: 12 }}>
                      {formatDate(item.created_at)}
                    </span>
                  </div>
                  <strong>{item.summary_text}</strong>
                  {item.user_utterance && (
                    <div className="muted" style={{ fontSize: 13, marginTop: 4 }}>
                      Asked: &ldquo;{item.user_utterance}&rdquo;
                    </div>
                  )}
                  {item.understood_intent && (
                    <div className="muted" style={{ fontSize: 12, marginTop: 2 }}>
                      Understood intent: {item.understood_intent}
                    </div>
                  )}
                </div>

                {item.session_id && (
                  <button
                    className="btn btn-secondary"
                    onClick={() => onOpenConversation(item.session_id!)}
                  >
                    View conversation
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
      <div className="card" style={{ marginTop: 20 }}>
        <h2 style={{ marginTop: 0, fontFamily: "var(--font-serif)" }}>
          Travel Requests
        </h2>
        <p className="muted" style={{ fontSize: 13 }}>
          Asking about a fare never books a ride. Rides are marked confirmed only
          after explicit mother confirmation and provider confirmation.
        </p>
        {!travelPage || travelPage.items.length === 0 ? (
          <p className="muted">No travel requests recorded yet.</p>
        ) : (
          <div className="message-list">
            {travelPage.items.map((t) => (
              <div key={t.id} className="message-row">
                <div style={{ flex: 1, minWidth: 240 }}>
                  <div className="row-gap" style={{ marginBottom: 6, flexWrap: "wrap" }}>
                    <span className="badge badge-honey">
                      {t.status.replace(/_/g, " ")}
                    </span>
                    <span className="badge badge-muted">
                      {t.vehicle_category} · {t.provider}
                    </span>
                    <span className="badge badge-muted">
                      Fare: {t.fare_source === "unavailable"
                        ? "Unavailable"
                        : t.quoted_fare != null
                        ? `${t.currency} ${t.quoted_fare}`
                        : t.estimated_fare != null
                        ? `~${t.currency} ${t.estimated_fare}`
                        : "Unavailable"}
                    </span>
                    <span className="muted" style={{ fontSize: 12 }}>
                      {formatDate(t.created_at)}
                    </span>
                  </div>
                  <strong>
                    {t.pickup_location ? `${t.pickup_location} → ` : ""}
                    {t.destination}
                  </strong>
                  <div className="muted" style={{ fontSize: 13, marginTop: 4 }}>
                    Asked: &ldquo;{t.source_utterance}&rdquo;
                  </div>
                  {t.error_message && (
                    <div className="muted" style={{ fontSize: 12, marginTop: 2 }}>
                      Note: {t.error_message}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
