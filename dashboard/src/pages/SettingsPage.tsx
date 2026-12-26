import { useEffect, useState } from "react";
import { SakhieWebClient } from "../services/apiClient";
import type { MemoryPreference } from "../types/api";

interface SettingsPageProps {
  client: SakhieWebClient;
  userId: string;
  baseUrl: string;
  onUpdateDevIdentity: (userId: string, baseUrl: string) => void;
}

export function SettingsPage({
  client,
  userId,
  baseUrl,
  onUpdateDevIdentity
}: SettingsPageProps) {
  const [draftUser, setDraftUser] = useState(userId);
  const [draftUrl, setDraftUrl] = useState(baseUrl);
  const [pref, setPref] = useState<MemoryPreference | null>(null);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setDraftUser(userId);
    setDraftUrl(baseUrl);
  }, [userId, baseUrl]);

  useEffect(() => {
    if (!userId) return;
    let cancelled = false;
    client
      .getMemoryPreference()
      .then((res) => {
        if (!cancelled) setPref(res);
      })
      .catch(() => {
        if (!cancelled) setPref(null);
      });
    return () => {
      cancelled = true;
    };
  }, [client, userId]);

  const handleToggleMemory = async () => {
    if (!pref) return;
    setSaving(true);
    setError(null);
    setMessage(null);
    try {
      const updated = await client.updateMemoryPreference(!pref.memory_enabled);
      setPref(updated);
      setMessage(
        updated.memory_enabled
          ? "Automatic personal memory collection is now enabled."
          : "Automatic personal memory collection is now paused."
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update preference.");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveDevConfig = (e: React.FormEvent) => {
    e.preventDefault();
    onUpdateDevIdentity(draftUser.trim(), draftUrl.trim());
    setMessage("Connection settings updated for this browser session.");
  };

  return (
    <div>
      <section className="hero-greeting">
        <h1>Communication Settings</h1>
        <p>Manage preferences backed by the Sakhie server.</p>
      </section>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      <div className="card" style={{ marginBottom: 18 }}>
        <h2 style={{ fontFamily: "var(--font-serif)", margin: "0 0 8px", fontSize: 21 }}>
          Personal Memory Consent
        </h2>
        <p className="muted" style={{ margin: "0 0 14px", fontSize: 14 }}>
          Controls whether Sakhie extracts new memories from conversations for this account.
        </p>
        {pref ? (
          <div className="row-gap" style={{ justifyContent: "space-between" }}>
            <span className={pref.memory_enabled ? "badge badge-sage" : "badge badge-muted"}>
              {pref.memory_enabled ? "Enabled" : "Paused"}
            </span>
            <button
              className="btn btn-secondary"
              onClick={() => void handleToggleMemory()}
              disabled={saving}
            >
              {pref.memory_enabled ? "Pause memory collection" : "Enable memory collection"}
            </button>
          </div>
        ) : (
          <p className="muted" style={{ margin: 0, fontSize: 14 }}>
            Connect a valid development user ID below to load server-backed preferences.
          </p>
        )}
      </div>

      <div className="card">
        <h2 style={{ fontFamily: "var(--font-serif)", margin: "0 0 8px", fontSize: 21 }}>
          Development Connection (Temporary)
        </h2>
        <div className="alert alert-info">
          <strong>Not production authentication:</strong> <code>X-User-Id</code> is a temporary
          development boundary. Production accounts and QR-based family pairing are planned for
          Stage 7.
        </div>
        <form onSubmit={handleSaveDevConfig}>
          <div className="field">
            <label htmlFor="api-base-url">Backend API URL</label>
            <input
              id="api-base-url"
              type="url"
              value={draftUrl}
              onChange={(e) => setDraftUrl(e.target.value)}
              placeholder="http://localhost:8000"
              required
            />
          </div>
          <div className="field">
            <label htmlFor="dev-user-id">Development User ID (X-User-Id)</label>
            <input
              id="dev-user-id"
              type="text"
              value={draftUser}
              onChange={(e) => setDraftUser(e.target.value)}
              placeholder="e.g., son-demo-01"
            />
          </div>
          <button type="submit" className="btn btn-primary">
            Apply Connection
          </button>
        </form>
      </div>
    </div>
  );
}
