import { useCallback, useEffect, useState } from "react";
import type { SakhieWebClient } from "../services/apiClient";
import type {
  ContactType,
  FamilyRelationship,
  HelpRequest,
  TrustedContact
} from "../types/api";

interface Props {
  client: SakhieWebClient;
  relationship: FamilyRelationship | null;
}

function statusBadgeClass(status: string): string {
  if (status === "contact_connected") return "badge-sage";
  if (
    status === "awaiting_confirmation" ||
    status === "contact_selected" ||
    status === "initiating_contact" ||
    status === "contact_attempted"
  ) {
    return "badge-honey";
  }
  if (status === "failed") return "badge-danger";
  return "badge-muted";
}

function formatDeliveryLabel(status: string): string {
  if (status === "pending_no_push_provider") {
    return "Pending — no push provider configured";
  }
  return status.replace(/_/g, " ");
}

export function SafetyPage({ client, relationship }: Props) {
  const [contacts, setContacts] = useState<TrustedContact[]>([]);
  const [events, setEvents] = useState<HelpRequest[]>([]);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [contactName, setContactName] = useState("");
  const [relationshipLabel, setRelationshipLabel] = useState("son");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [priority, setPriority] = useState(1);
  const [contactType, setContactType] = useState<ContactType>("family");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [c, e] = await Promise.all([
        client.listTrustedContacts(),
        client.listFamilySafetyEvents()
      ]);
      setContacts(c);
      setEvents(e);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not load safety information."
      );
    } finally {
      setLoading(false);
    }
  }, [client]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleAddContact = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!relationship) return;
    setBusy(true);
    setError(null);
    try {
      await client.createTrustedContact({
        relationship_id: relationship.id,
        contact_name: contactName.trim(),
        relationship_label: relationshipLabel.trim(),
        phone_number: phoneNumber.trim(),
        priority,
        contact_type: contactType
      });
      setContactName("");
      setPhoneNumber("");
      setPriority(1);
      await load();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not add trusted contact."
      );
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (id: string, name: string) => {
    if (!window.confirm(`Remove ${name} from trusted contacts?`)) return;
    setBusy(true);
    setError(null);
    try {
      await client.deleteTrustedContact(id);
      await load();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not remove trusted contact."
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <div className="hero-greeting">
        <h1>Safety &amp; Trusted Contacts</h1>
        <p>
          Manage trusted contacts for {relationship?.elderly_name || "Amma"} and
          review help requests. Opening the Android dialer is recorded as{" "}
          <strong>contact attempted</strong>, never as a connected call.
        </p>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        <h2>Add trusted contact</h2>
        {!relationship ? (
          <p className="muted">
            Connect with your mother on the Connection page before adding trusted
            contacts.
          </p>
        ) : (
          <form onSubmit={handleAddContact} className="stack">
            <div className="row-gap" style={{ flexWrap: "wrap" }}>
              <label style={{ flex: "1 1 180px" }}>
                <span className="muted">Name</span>
                <input
                  type="text"
                  required
                  value={contactName}
                  onChange={(e) => setContactName(e.target.value)}
                  placeholder="Arvind"
                  style={{ width: "100%", marginTop: 4 }}
                />
              </label>

              <label style={{ flex: "1 1 140px" }}>
                <span className="muted">Relationship</span>
                <input
                  type="text"
                  required
                  value={relationshipLabel}
                  onChange={(e) => setRelationshipLabel(e.target.value)}
                  placeholder="son"
                  style={{ width: "100%", marginTop: 4 }}
                />
              </label>

              <label style={{ flex: "1 1 180px" }}>
                <span className="muted">Phone number</span>
                <input
                  type="tel"
                  required
                  value={phoneNumber}
                  onChange={(e) => setPhoneNumber(e.target.value)}
                  placeholder="+91 98765 43210"
                  style={{ width: "100%", marginTop: 4 }}
                />
              </label>
            </div>

            <div className="row-gap" style={{ flexWrap: "wrap", alignItems: "flex-end" }}>
              <label style={{ flex: "0 1 160px" }}>
                <span className="muted">Contact type</span>
                <select
                  value={contactType}
                  onChange={(e) => setContactType(e.target.value as ContactType)}
                  style={{ width: "100%", marginTop: 4 }}
                >
                  <option value="family">Family</option>
                  <option value="neighbor">Neighbor</option>
                  <option value="doctor">Doctor</option>
                  <option value="caregiver">Caregiver</option>
                  <option value="other">Other</option>
                </select>
              </label>

              <label style={{ flex: "0 1 100px" }}>
                <span className="muted">Priority</span>
                <input
                  type="number"
                  min={1}
                  max={20}
                  value={priority}
                  onChange={(e) => setPriority(Number(e.target.value) || 1)}
                  style={{ width: "100%", marginTop: 4 }}
                />
              </label>

              <button type="submit" className="btn btn-primary" disabled={busy}>
                {busy ? "Saving..." : "Add contact"}
              </button>
            </div>
          </form>
        )}
      </div>

      <div className="card">
        <h2>Trusted contacts</h2>
        {loading ? (
          <p className="muted">Loading contacts...</p>
        ) : contacts.length === 0 ? (
          <p className="muted">No trusted contacts configured yet.</p>
        ) : (
          <div className="stack">
            {contacts.map((c) => (
              <div
                key={c.id}
                className="row-gap"
                style={{
                  justifyContent: "space-between",
                  borderBottom: "1px solid var(--border)",
                  paddingBottom: 12
                }}
              >
                <div>
                  <strong>{c.contact_name}</strong>{" "}
                  <span className="badge badge-muted">{c.relationship_label}</span>{" "}
                  <span className="badge badge-muted">{c.contact_type}</span>
                  <div className="muted" style={{ fontSize: 14, marginTop: 2 }}>
                    {c.phone_number} · Priority {c.priority}
                  </div>
                </div>
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={busy}
                  onClick={() => void handleDelete(c.id, c.contact_name)}
                >
                  Remove
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="card">
        <h2>Recent help requests</h2>
        {loading ? (
          <p className="muted">Loading safety events...</p>
        ) : events.length === 0 ? (
          <p className="muted">No help requests recorded.</p>
        ) : (
          <div className="stack">
            {events.map((req) => (
              <div
                key={req.id}
                style={{
                  borderBottom: "1px solid var(--border)",
                  paddingBottom: 14
                }}
              >
                <div className="row-gap" style={{ flexWrap: "wrap" }}>
                  <strong>{req.intent.replace(/_/g, " ")}</strong>
                  <span className={`badge ${statusBadgeClass(req.status)}`}>
                    {req.status.replace(/_/g, " ")}
                  </span>
                  {req.is_urgent && (
                    <span className="badge badge-danger">Urgent</span>
                  )}
                  <span className="badge badge-muted">
                    Alert: {formatDeliveryLabel(req.alert_delivery_status)}
                  </span>
                </div>
                <div className="muted" style={{ fontSize: 14, marginTop: 6 }}>
                  &ldquo;{req.source_utterance}&rdquo;
                </div>
                <div className="muted" style={{ fontSize: 13, marginTop: 4 }}>
                  {new Date(req.created_at).toLocaleString()}
                </div>
                {req.events.length > 0 && (
                  <ul style={{ marginTop: 8, paddingLeft: 18, fontSize: 13 }}>
                    {req.events.map((ev) => (
                      <li key={ev.id}>
                        <strong>{ev.event_type.replace(/_/g, " ")}</strong>
                        {ev.details ? ` — ${ev.details}` : ""}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
