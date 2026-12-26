import { useCallback, useEffect, useState } from "react";
import type { SakhieWebClient } from "../services/apiClient";
import type {
  FamilyRelationship,
  FamilyReminder,
  FamilyReminderCategory,
  FamilyReminderScheduleType
} from "../types/api";

interface Props {
  client: SakhieWebClient;
  relationship: FamilyRelationship | null;
}

function statusBadge(status: string): string {
  if (status === "active" || status === "speech_completed" || status === "acknowledged") return "badge-sage";
  if (status === "paused" || status === "synchronized_to_device" || status === "notification_displayed") return "badge-honey";
  if (status === "cancelled" || status === "delivery_failed" || status === "missed") return "badge-danger";
  return "badge-muted";
}

function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}

function defaultTz(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Kolkata";
  } catch {
    return "Asia/Kolkata";
  }
}

export function RemindersPage({ client, relationship }: Props) {
  const [items, setItems] = useState<FamilyReminder[]>([]);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [title, setTitle] = useState("");
  const [category, setCategory] = useState<FamilyReminderCategory>("meal");
  const [spokenMessage, setSpokenMessage] = useState("Amma, it's time to have your breakfast.");
  const [time, setTime] = useState("08:30");
  const [scheduleType, setScheduleType] = useState<FamilyReminderScheduleType>("daily");
  const [timezone, setTimezone] = useState(defaultTz);

  const load = useCallback(async () => {
    if (!relationship) {
      setItems([]);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const list = await client.listFamilyReminders();
      setItems(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load reminders.");
    } finally {
      setLoading(false);
    }
  }, [client, relationship]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!relationship) return;
    setBusy(true);
    setError(null);
    try {
      await client.createFamilyReminder({
        relationship_id: relationship.id,
        title: title.trim() || "Daily reminder",
        category,
        spoken_message: spokenMessage.trim(),
        schedule_type: scheduleType,
        scheduled_local_time: time,
        timezone,
        recurrence_days: scheduleType === "weekdays" ? [0, 1, 2, 3, 4, 5] : undefined,
        start_date: todayIso()
      });
      setTitle("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create reminder.");
    } finally {
      setBusy(false);
    }
  };

  const handleAction = async (id: string, action: "pause" | "resume" | "cancel") => {
    if (action === "cancel" && !window.confirm("Cancel this reminder and stop future notifications?")) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      if (action === "pause") await client.pauseFamilyReminder(id);
      if (action === "resume") await client.resumeFamilyReminder(id);
      if (action === "cancel") await client.cancelFamilyReminder(id);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update reminder.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <div className="hero-greeting">
        <h1>Reminders</h1>
        <p>
          Schedule gentle daily reminders for {relationship?.elderly_name || "Amma"}. Sakhie
          speaks them naturally without mentioning who set them up.
        </p>
      </div>

      {!relationship && (
        <div className="alert alert-info">
          Connect with your mother on the <strong>Connection</strong> page before creating reminders.
        </div>
      )}

      {error && <div className="alert alert-error">{error}</div>}

      <div className="card" style={{ marginBottom: 20 }}>
        <h2 style={{ marginTop: 0, fontFamily: "var(--font-serif)", fontSize: 20 }}>
          Create reminder
        </h2>
        <form onSubmit={(e) => void handleCreate(e)}>
          <div className="grid-2">
            <div className="field">
              <label htmlFor="rem-title">Title</label>
              <input
                id="rem-title"
                required
                placeholder="Breakfast"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="rem-category">Category</label>
              <select
                id="rem-category"
                value={category}
                onChange={(e) => setCategory(e.target.value as FamilyReminderCategory)}
              >
                <option value="meal">Meal / Food</option>
                <option value="medicine">Medicine</option>
                <option value="activity">Daily activity</option>
                <option value="custom">Custom</option>
              </select>
            </div>
          </div>

          <div className="field">
            <label htmlFor="rem-msg">Spoken message (warm &amp; natural)</label>
            <input
              id="rem-msg"
              required
              maxLength={300}
              value={spokenMessage}
              onChange={(e) => setSpokenMessage(e.target.value)}
              placeholder="Amma, it's time to have your breakfast."
            />
          </div>

          <div className="grid-3">
            <div className="field">
              <label htmlFor="rem-time">Time</label>
              <input
                id="rem-time"
                type="time"
                required
                value={time}
                onChange={(e) => setTime(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="rem-rec">Recurrence</label>
              <select
                id="rem-rec"
                value={scheduleType}
                onChange={(e) => setScheduleType(e.target.value as FamilyReminderScheduleType)}
              >
                <option value="daily">Every day</option>
                <option value="weekdays">Monday to Saturday</option>
                <option value="once">Once</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="rem-tz">Timezone</label>
              <input
                id="rem-tz"
                required
                value={timezone}
                onChange={(e) => setTimezone(e.target.value)}
              />
            </div>
          </div>

          <button className="btn btn-primary" disabled={busy || !relationship} type="submit">
            {busy ? "Saving..." : "Save reminder"}
          </button>
        </form>
      </div>

      <div className="card">
        <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 14 }}>
          <h2 style={{ margin: 0, fontFamily: "var(--font-serif)", fontSize: 20 }}>
            Scheduled reminders
          </h2>
          <button className="btn btn-secondary" onClick={() => void load()} disabled={loading}>
            Refresh
          </button>
        </div>

        {loading ? (
          <p className="muted">Loading reminders…</p>
        ) : items.length === 0 ? (
          <p className="muted">No reminders yet. Add a breakfast, tablet, or walk reminder above.</p>
        ) : (
          <div className="message-list">
            {items.map((rem) => {
              const nextOcc = rem.upcoming_occurrences[0];
              return (
                <div key={rem.id} className="stat-card">
                  <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 6 }}>
                    <div className="row-gap">
                      <strong>{rem.title}</strong>
                      <span className="badge badge-muted">{rem.category}</span>
                      <span className={`badge ${statusBadge(rem.status)}`}>{rem.status}</span>
                    </div>
                    <span className="muted" style={{ fontSize: 13 }}>
                      {rem.scheduled_local_time} ({rem.timezone}) · {rem.schedule_type}
                    </span>
                  </div>
                  <p style={{ margin: "4px 0 8px", fontSize: 15 }}>
                    &ldquo;{rem.spoken_message}&rdquo;
                  </p>
                  {nextOcc && (
                    <div className="row-gap" style={{ marginBottom: 10, fontSize: 13 }}>
                      <span className="muted">Next occurrence delivery:</span>
                      <span className={`badge ${statusBadge(nextOcc.status)}`}>
                        {nextOcc.status.replace(/_/g, " ")}
                      </span>
                    </div>
                  )}
                  <div className="row-gap">
                    {rem.status === "active" && (
                      <button
                        className="btn btn-secondary"
                        disabled={busy}
                        onClick={() => void handleAction(rem.id, "pause")}
                      >
                        Pause
                      </button>
                    )}
                    {rem.status === "paused" && (
                      <button
                        className="btn btn-sage"
                        disabled={busy}
                        onClick={() => void handleAction(rem.id, "resume")}
                      >
                        Resume
                      </button>
                    )}
                    {rem.status !== "cancelled" && (
                      <button
                        className="btn btn-danger"
                        disabled={busy}
                        onClick={() => void handleAction(rem.id, "cancel")}
                      >
                        Cancel
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
