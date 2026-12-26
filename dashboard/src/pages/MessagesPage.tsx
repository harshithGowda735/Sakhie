import { useEffect, useRef, useState } from "react";
import type { FamilyVoiceMessage, SentMessagesPage } from "../types/api";
import { SakhieWebClient } from "../services/apiClient";
import { formatDuration } from "../services/wavRecorder";

interface MessagesPageProps {
  client: SakhieWebClient;
  sentPage: SentMessagesPage | null;
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
}

export function MessagesPage({
  client,
  sentPage,
  loading,
  error,
  onRefresh
}: MessagesPageProps) {
  const [activeId, setActiveId] = useState<string | null>(null);
  const [loadingId, setLoadingId] = useState<string | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [playError, setPlayError] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    return () => {
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, [audioUrl]);

  const handlePlay = async (msg: FamilyVoiceMessage) => {
    if (activeId === msg.id && audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      setActiveId(null);
      return;
    }

    setPlayError(null);
    setLoadingId(msg.id);
    try {
      const blob = await client.fetchMessageAudioBlob(msg.audio_endpoint);
      if (audioUrl) URL.revokeObjectURL(audioUrl);
      const url = URL.createObjectURL(blob);
      setAudioUrl(url);
      setActiveId(msg.id);
    } catch (err) {
      setPlayError(
        err instanceof Error ? err.message : "Could not load this recording."
      );
    } finally {
      setLoadingId(null);
    }
  };

  return (
    <div>
      <section className="hero-greeting">
        <div className="row-gap" style={{ justifyContent: "space-between" }}>
          <div>
            <h1>Sent Voice Messages</h1>
            <p>Review every recording you have shared and see whether it has been heard.</p>
          </div>
          <button className="btn btn-secondary" onClick={onRefresh} disabled={loading}>
            Refresh
          </button>
        </div>
      </section>

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      {playError && (
        <div className="alert alert-error" role="alert">
          {playError}
        </div>
      )}

      {loading && !sentPage ? (
        <div className="card">
          <p className="muted" style={{ margin: 0 }}>
            Loading your sent voice messages…
          </p>
        </div>
      ) : !sentPage || sentPage.items.length === 0 ? (
        <div className="card">
          <p className="muted" style={{ margin: 0 }}>
            You haven&apos;t sent any voice messages yet. Record your first note whenever you&apos;re
            ready.
          </p>
        </div>
      ) : (
        <div className="message-list">
          {sentPage.items.map((msg) => {
            const isPlaying = activeId === msg.id;
            const isLoading = loadingId === msg.id;
            return (
              <div key={msg.id} className="message-row" style={{ flexDirection: "column", alignItems: "stretch" }}>
                <div className="row-gap" style={{ justifyContent: "space-between" }}>
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 16 }}>
                      {new Date(msg.created_at).toLocaleString()}
                    </div>
                    <div className="muted" style={{ fontSize: 13 }}>
                      Duration: {msg.duration_seconds ? formatDuration(msg.duration_seconds) : "—"}
                      {msg.played_at
                        ? ` • Heard ${new Date(msg.played_at).toLocaleString()}`
                        : ""}
                    </div>
                  </div>
                  <div className="row-gap">
                    <StatusBadge status={msg.status} />
                    <button
                      className={isPlaying ? "btn btn-secondary" : "btn btn-sage"}
                      onClick={() => void handlePlay(msg)}
                      disabled={isLoading}
                    >
                      {isLoading ? "Loading…" : isPlaying ? "Stop" : "Play"}
                    </button>
                  </div>
                </div>
                {isPlaying && audioUrl && (
                  <audio
                    ref={audioRef}
                    controls
                    autoPlay
                    src={audioUrl}
                    onEnded={() => setActiveId(null)}
                    style={{ width: "100%", marginTop: 12 }}
                  />
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

function StatusBadge({ status }: { status: FamilyVoiceMessage["status"] }) {
  if (status === "played") return <span className="badge badge-sage">Played</span>;
  if (status === "delivered") return <span className="badge badge-honey">Available / Retrieved</span>;
  return <span className="badge badge-muted">Uploaded</span>;
}
