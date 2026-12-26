import { useCallback, useEffect, useState } from "react";
import type { SakhieWebClient } from "../services/apiClient";
import type {
  FamilyConversationDetail,
  FamilyConversationsPage
} from "../types/api";

interface Props {
  client: SakhieWebClient;
  initialSessionId: string | null;
  onClearInitialSession: () => void;
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
}

function languageLabel(code: string): string {
  if (code === "kn-IN") return "Kannada";
  if (code === "hi-IN") return "Hindi";
  if (code === "en-IN") return "English";
  return code;
}

export function ConversationsPage({
  client,
  initialSessionId,
  onClearInitialSession
}: Props) {
  const [page, setPage] = useState<FamilyConversationsPage | null>(null);
  const [selected, setSelected] = useState<FamilyConversationDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadList = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await client.listConversations();
      setPage(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not load conversation history."
      );
    } finally {
      setLoading(false);
    }
  }, [client]);

  const openSession = useCallback(
    async (sessionId: string) => {
      setDetailLoading(true);
      setError(null);
      try {
        const detail = await client.getConversationDetail(sessionId);
        setSelected(detail);
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "Could not load this conversation."
        );
      } finally {
        setDetailLoading(false);
      }
    },
    [client]
  );

  useEffect(() => {
    void loadList();
  }, [loadList]);

  useEffect(() => {
    if (initialSessionId) {
      void openSession(initialSessionId);
      onClearInitialSession();
    }
  }, [initialSessionId, openSession, onClearInitialSession]);

  return (
    <div>
      <div className="hero-greeting">
        <h1>Conversation History</h1>
        <p>
          Review conversations from your mother&apos;s phone, subject to family
          authorization and consent.
        </p>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="alert alert-info">
        Raw voice-turn audio from Sakhie conversations is not retained in Stage 6. Only
        available transcripts and genuine son-to-mother voice recordings are stored.
      </div>

      {selected ? (
        <div className="card">
          <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 18 }}>
            <div>
              <h2 style={{ margin: 0, fontFamily: "var(--font-serif)" }}>
                {selected.elderly_name} — {languageLabel(selected.language_code)}
              </h2>
              <p className="muted" style={{ margin: "4px 0 0", fontSize: 13 }}>
                Started {formatDate(selected.started_at)} · Session status: {selected.status}
              </p>
            </div>
            <button className="btn btn-secondary" onClick={() => setSelected(null)}>
              Back to list
            </button>
          </div>

          {detailLoading && <p className="muted">Loading transcript...</p>}

          {selected.messages.length === 0 ? (
            <p className="muted">Transcription is unavailable for this session.</p>
          ) : (
            <div className="message-list" style={{ marginBottom: 20 }}>
              {selected.messages.map((msg) => {
                const isMother = msg.role === "user";
                return (
                  <div
                    key={msg.id}
                    className="stat-card"
                    style={{
                      background: isMother ? "var(--bg-ivory)" : "var(--accent-honey-soft)"
                    }}
                  >
                    <div
                      className="row-gap"
                      style={{ justifyContent: "space-between", marginBottom: 6 }}
                    >
                      <span className={`badge ${isMother ? "badge-muted" : "badge-honey"}`}>
                        {isMother ? "Mother" : "Sakhie"}
                      </span>
                      <span className="muted" style={{ fontSize: 12 }}>
                        {formatDate(msg.created_at)}
                      </span>
                    </div>
                    <p style={{ margin: 0, whiteSpace: "pre-wrap" }}>{msg.text}</p>
                    <p className="muted" style={{ margin: "6px 0 0", fontSize: 12 }}>
                      {msg.audio_retained
                        ? "Audio available."
                        : "Audio not retained for this turn."}
                    </p>
                  </div>
                );
              })}
            </div>
          )}

          {selected.activities.length > 0 && (
            <div style={{ borderTop: "1px solid var(--border-warm)", paddingTop: 16 }}>
              <h3 style={{ margin: "0 0 10px", fontFamily: "var(--font-serif)" }}>
                Linked actions from this conversation
              </h3>
              <div className="message-list">
                {selected.activities.map((a) => (
                  <div key={a.id} className="message-row">
                    <div>
                      <strong>{a.summary_text}</strong>
                      <div className="muted" style={{ fontSize: 13 }}>
                        Action: {a.action_type} · Source: {a.source}
                      </div>
                    </div>
                    <span className="badge badge-honey">{a.status.replace(/_/g, " ")}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      ) : (
        <div className="card">
          <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 16 }}>
            <h2 style={{ margin: 0, fontFamily: "var(--font-serif)" }}>
              Recent sessions
            </h2>
            <button className="btn btn-secondary" onClick={() => void loadList()}>
              Refresh
            </button>
          </div>

          {loading ? (
            <p className="muted">Loading conversations...</p>
          ) : !page || page.items.length === 0 ? (
            <p className="muted">
              No conversations are visible yet. Once your mother talks with Sakhie and
              your family relationship is linked, sessions will appear here.
            </p>
          ) : (
            <div className="message-list">
              {page.items.map((session) => (
                <div key={session.id} className="message-row">
                  <div style={{ flex: 1, minWidth: 220 }}>
                    <div className="row-gap" style={{ marginBottom: 6 }}>
                      <strong>{session.elderly_name}</strong>
                      <span className="badge badge-muted">
                        {languageLabel(session.language_code)}
                      </span>
                      <span className="badge badge-sage">{session.status}</span>
                    </div>
                    <p style={{ margin: 0, fontSize: 14 }}>
                      {session.latest_text || "Transcription unavailable."}
                    </p>
                    <div className="muted" style={{ fontSize: 12, marginTop: 4 }}>
                      {formatDate(session.last_activity_at)} · {session.message_count} message(s) · Audio not retained
                    </div>
                  </div>
                  <button
                    className="btn btn-primary"
                    onClick={() => void openSession(session.id)}
                  >
                    Open
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
