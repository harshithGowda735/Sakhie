import { useCallback, useEffect, useState } from "react";
import QRCode from "qrcode";
import type { SakhieWebClient } from "../services/apiClient";
import type {
  InvitationCreateResponse,
  InvitationSummary,
  PairedRelationship
} from "../types/api";

interface Props {
  client: SakhieWebClient;
  isAuthenticated: boolean;
  onRequireSignIn: () => void;
}

function statusBadgeClass(status: string): string {
  if (status === "accepted") return "badge-sage";
  if (status === "pending") return "badge-honey";
  if (status === "rejected" || status === "revoked") return "badge-danger";
  return "badge-muted";
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
}

export function FamilyConnectionPage({
  client,
  isAuthenticated,
  onRequireSignIn
}: Props) {
  const [relationships, setRelationships] = useState<PairedRelationship[]>([]);
  const [invitations, setInvitations] = useState<InvitationSummary[]>([]);
  const [activeInvite, setActiveInvite] = useState<InvitationCreateResponse | null>(null);
  const [qrDataUrl, setQrDataUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!isAuthenticated) return;
    setLoading(true);
    setError(null);
    try {
      const [rels, invs] = await Promise.all([
        client.listPairedRelationships(),
        client.listInvitations()
      ]);
      setRelationships(rels);
      setInvitations(invs);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not load family connection status."
      );
    } finally {
      setLoading(false);
    }
  }, [client, isAuthenticated]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleGenerateInvite = async () => {
    setBusy(true);
    setError(null);
    try {
      const created = await client.createInvitation("son");
      setActiveInvite(created);
      const dataUrl = await QRCode.toDataURL(created.qr_payload, {
        width: 240,
        margin: 2
      });
      setQrDataUrl(dataUrl);
      await loadData();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not generate QR invitation."
      );
    } finally {
      setBusy(false);
    }
  };

  const handleCancelInvite = async (invitationId: string) => {
    setBusy(true);
    setError(null);
    try {
      await client.cancelInvitation(invitationId);
      if (activeInvite?.id === invitationId) {
        setActiveInvite(null);
        setQrDataUrl(null);
      }
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not cancel invitation.");
    } finally {
      setBusy(false);
    }
  };

  if (!isAuthenticated) {
    return (
      <div className="card">
        <h2 style={{ marginTop: 0, fontFamily: "var(--font-serif)" }}>
          Sign in required
        </h2>
        <p className="muted">
          Generating secure QR invitations and viewing your mother&apos;s consent
          permissions requires a verified account sign-in.
        </p>
        <button className="btn btn-primary" onClick={onRequireSignIn}>
          Sign in / Create account
        </button>
      </div>
    );
  }

  return (
    <div>
      <div className="hero-greeting">
        <h1>Family Connection &amp; Privacy</h1>
        <p>
          Invite your mother using a single-use QR code. She stays in complete control
          and decides what information to share.
        </p>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <h2 style={{ marginTop: 0, fontFamily: "var(--font-serif)" }}>
            Connect Mother&apos;s Phone
          </h2>
          <p className="muted" style={{ fontSize: 14 }}>
            Your mother scans this QR code or enters the connection code inside Sakhie on
            her phone — no email or password required. Scanning does not connect
            automatically; she must explicitly accept and choose permissions.
          </p>

          <button
            className="btn btn-primary btn-lg"
            disabled={busy}
            onClick={() => void handleGenerateInvite()}
          >
            {busy ? "Generating..." : "Generate QR Invitation"}
          </button>

          {activeInvite && qrDataUrl && (
            <div
              className="stat-card"
              style={{ marginTop: 18, textAlign: "center" }}
            >
              <img
                src={qrDataUrl}
                alt="Single-use family invitation QR code"
                width={220}
                height={220}
                style={{ borderRadius: 12, background: "#fff", padding: 8 }}
              />
              <div style={{ marginTop: 10 }}>
                <span className="badge badge-honey">Pending acceptance</span>
              </div>
              <p className="muted" style={{ fontSize: 12, margin: "8px 0" }}>
                Expires: {formatDate(activeInvite.expires_at)}
              </p>
              <div style={{ margin: "10px 0", padding: "8px 12px", borderRadius: 8, background: "var(--bg)" }}>
                <div className="muted" style={{ fontSize: 12, marginBottom: 4 }}>
                  Connection code (enter manually on mother&apos;s phone)
                </div>
                <code style={{ fontSize: 13, fontWeight: 600, wordBreak: "break-all" }}>
                  {activeInvite.raw_token}
                </code>
                <div style={{ marginTop: 8 }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{ padding: "4px 12px", fontSize: 12 }}
                    onClick={() => void navigator.clipboard?.writeText(activeInvite.raw_token)}
                  >
                    Copy code
                  </button>
                </div>
              </div>
              <button
                className="btn btn-danger"
                style={{ marginTop: 8 }}
                disabled={busy}
                onClick={() => void handleCancelInvite(activeInvite.id)}
              >
                Cancel invitation
              </button>
            </div>
          )}
        </div>

        <div className="card">
          <div
            className="row-gap"
            style={{ justifyContent: "space-between", marginBottom: 12 }}
          >
            <h2 style={{ margin: 0, fontFamily: "var(--font-serif)" }}>
              Connected family
            </h2>
            <button className="btn btn-secondary" onClick={() => void loadData()}>
              Refresh
            </button>
          </div>

          {loading ? (
            <p className="muted">Loading connections...</p>
          ) : relationships.length === 0 ? (
            <p className="muted">
              No family connections yet. Generate an invitation QR code for your mother
              to scan.
            </p>
          ) : (
            <div className="message-list">
              {relationships.map((rel) => (
                <div key={rel.id} className="stat-card">
                  <div
                    className="row-gap"
                    style={{ justifyContent: "space-between", marginBottom: 8 }}
                  >
                    <strong>{rel.elderly_name}</strong>
                    <span className={`badge ${statusBadgeClass(rel.status)}`}>
                      {rel.status}
                    </span>
                  </div>

                  {rel.status === "revoked" ? (
                    <p className="muted" style={{ fontSize: 13, margin: 0 }}>
                      Your mother disconnected this relationship. You no longer have
                      access to her shared data.
                    </p>
                  ) : rel.consents ? (
                    <div style={{ fontSize: 13 }}>
                      <p className="muted" style={{ margin: "0 0 8px" }}>
                        Permissions granted by your mother (read-only — only she can
                        change or revoke these):
                      </p>
                      <ul style={{ margin: 0, paddingLeft: 18 }}>
                        <li>
                          Conversation transcripts:{" "}
                          <strong>
                            {rel.consents.share_conversation_transcripts
                              ? "Shared"
                              : "Private"}
                          </strong>
                        </li>
                        <li>
                          Activity history:{" "}
                          <strong>
                            {rel.consents.share_activity_history
                              ? "Shared"
                              : "Private"}
                          </strong>
                        </li>
                        <li>
                          Voice message status:{" "}
                          <strong>
                            {rel.consents.share_voice_message_status
                              ? "Shared"
                              : "Private"}
                          </strong>
                        </li>
                        <li>
                          Payment requests:{" "}
                          <strong>
                            {rel.consents.share_payment_requests
                              ? "Shared"
                              : "Private"}
                          </strong>
                        </li>
                        <li>
                          Medicine reminders:{" "}
                          <strong>
                            {rel.consents.share_medicine_reminders
                              ? "Shared"
                              : "Private"}
                          </strong>
                        </li>
                      </ul>
                    </div>
                  ) : (
                    <p className="muted" style={{ fontSize: 13, margin: 0 }}>
                      Legacy connection (no explicit consent record yet).
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0, fontFamily: "var(--font-serif)" }}>
          Invitation history
        </h2>
        {invitations.length === 0 ? (
          <p className="muted">No invitations created yet.</p>
        ) : (
          <div className="message-list">
            {invitations.map((inv) => (
              <div key={inv.id} className="message-row">
                <div>
                  <div className="row-gap">
                    <span className={`badge ${statusBadgeClass(inv.status)}`}>
                      {inv.status}
                    </span>
                    <span className="muted" style={{ fontSize: 13 }}>
                      Created {formatDate(inv.created_at)}
                    </span>
                  </div>
                  <div className="muted" style={{ fontSize: 12, marginTop: 4 }}>
                    Expires {formatDate(inv.expires_at)}
                  </div>
                </div>
                {inv.status === "pending" && (
                  <button
                    className="btn btn-secondary"
                    disabled={busy}
                    onClick={() => void handleCancelInvite(inv.id)}
                  >
                    Cancel
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
