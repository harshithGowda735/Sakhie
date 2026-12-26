import { useState } from "react";
import type { FamilyRelationship, FamilyVoiceMessage } from "../types/api";
import { SakhieWebClient } from "../services/apiClient";
import { formatDuration } from "../services/wavRecorder";
import { useVoiceRecorder } from "../hooks/useVoiceRecorder";

interface RecordMessagePageProps {
  client: SakhieWebClient;
  relationship: FamilyRelationship | null;
  onMessageSent: (msg: FamilyVoiceMessage) => void;
  onViewMessages: () => void;
}

export function RecordMessagePage({
  client,
  relationship,
  onMessageSent,
  onViewMessages
}: RecordMessagePageProps) {
  const recorder = useVoiceRecorder();
  const [sending, setSending] = useState(false);
  const [sendError, setSendError] = useState<string | null>(null);
  const [sentResult, setSentResult] = useState<FamilyVoiceMessage | null>(null);
  const [idemKey, setIdemKey] = useState<string>(() => makeIdemKey());

  const handleSend = async () => {
    if (!relationship || !recorder.audioBlob || sending) return;
    setSending(true);
    setSendError(null);
    try {
      const saved = await client.uploadVoiceMessage(
        recorder.audioBlob,
        relationship.id,
        idemKey
      );
      setSentResult(saved);
      setIdemKey(makeIdemKey());
      recorder.discard();
      onMessageSent(saved);
    } catch (err) {
      setSendError(
        err instanceof Error ? err.message : "Could not send your voice message. Please try again."
      );
    } finally {
      setSending(false);
    }
  };

  return (
    <div>
      <section className="hero-greeting">
        <h1>Record a Voice Message</h1>
        <p>
          {relationship
            ? `Speak naturally for ${relationship.elderly_name}. Your exact recording will be preserved.`
            : "Link a mother relationship before sending a voice message."}
        </p>
      </section>

      {!relationship && (
        <div className="alert alert-info">
          No mother relationship is currently linked to this account.
        </div>
      )}

      {recorder.error && (
        <div className="alert alert-error" role="alert">
          {recorder.error}
        </div>
      )}

      {sendError && (
        <div className="alert alert-error" role="alert">
          {sendError}
        </div>
      )}

      {sentResult && (
        <div className="alert alert-success" role="status">
          <strong>Uploaded successfully.</strong> Your message has been accepted by the server
          (status: <strong>{sentResult.status}</strong>). It will be marked played only after{" "}
          {relationship?.elderly_name || "Amma"} listens to it completely.
          <div className="row-gap" style={{ marginTop: 10 }}>
            <button className="btn btn-secondary" onClick={onViewMessages}>
              View sent messages
            </button>
          </div>
        </div>
      )}

      <div className="card recorder-panel">
        <div className="timer">{formatDuration(recorder.durationSeconds)}</div>

        {recorder.state === "recording" ? (
          <>
            <button
              className="record-circle recording"
              onClick={recorder.stopRecording}
              aria-label="Stop recording"
            >
              Stop
            </button>
            <p className="muted" style={{ margin: 0 }}>
              Recording your voice… Tap Stop when you are finished (up to 2:00).
            </p>
          </>
        ) : recorder.state === "preview" && recorder.previewUrl ? (
          <>
            <p style={{ margin: 0, fontWeight: 600 }}>Listen before sending</p>
            <audio controls src={recorder.previewUrl} style={{ width: "100%", maxWidth: 420 }} />
            <div className="row-gap" style={{ justifyContent: "center", marginTop: 8 }}>
              <button
                className="btn btn-secondary"
                onClick={recorder.discard}
                disabled={sending}
              >
                Discard &amp; re-record
              </button>
              <button
                className="btn btn-sage btn-lg"
                onClick={handleSend}
                disabled={sending || !relationship}
              >
                {sending ? "Sending…" : `Send to ${relationship?.elderly_name || "Amma"}`}
              </button>
            </div>
          </>
        ) : (
          <>
            <button
              className="record-circle"
              onClick={() => {
                setSentResult(null);
                setSendError(null);
                void recorder.startRecording();
              }}
              disabled={!relationship || recorder.state === "requesting" || sending}
              aria-label="Start recording"
            >
              {recorder.state === "requesting" ? "Starting…" : "Record"}
            </button>
            <p className="muted" style={{ margin: 0 }}>
              Tap Record to speak. You can preview your recording before sending.
            </p>
          </>
        )}
      </div>
    </div>
  );
}

function makeIdemKey(): string {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `web-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}
