import { useState } from "react";
import { ArrowLeft, ArrowRight, CheckCircle2, RotateCcw } from "lucide-react";

interface DemoStep {
  id: number;
  title: string;
  liveStatus: "Live in Sakhie" | "External Provider Pending";
  motherView: string;
  motherActionLabel?: string;
  sonView: string;
  note: string;
}

const STEPS: DemoStep[] = [
  {
    id: 1,
    title: "Mother speaks naturally",
    liveStatus: "Live in Sakhie",
    motherView: "“ನಮಸ್ಕಾರ ಸಾಕಿ, ನನ್ನ ಬೆಳಿಗ್ಗೆ ಹೇಗಿದೆ?” (Hello Sakhie, how is my morning?)",
    sonView: "Waiting for next synced conversation turn in Family Chats.",
    note: "Demo transcript only. Live Sakhie uses Sarvam Saaras v4 STT for Kannada, Hindi, and English."
  },
  {
    id: 2,
    title: "Sakhie replies with voice",
    liveStatus: "Live in Sakhie",
    motherView: "“ನಮಸ್ಕಾರ ಅಮ್ಮಾ! ನಿಮ್ಮ ಬೆಳಗಿನ ಉಪಹಾರದ ಸಮಯವಾಗಿದೆ.” (Spoken via Sarvam Bulbul v3, speaker: rupali)",
    sonView: "New conversation turn recorded with detected language (kn-IN) and timestamp.",
    note: "Real backend routes through MAIN_BRAIN=sarvam with FALLBACK=groq (text only)."
  },
  {
    id: 3,
    title: "Reminder delivered & completed",
    liveStatus: "Live in Sakhie",
    motherView: "Gentle spoken reminder: “Amma, it is time for your evening tablet.” (Never mentions who scheduled it.)",
    motherActionLabel: "Mark reminder completed",
    sonView: "Evening Tablet status: synced to mother's phone.",
    note: "Click the button to see the son's dashboard update inside this isolated demo."
  },
  {
    id: 4,
    title: "Travel fare request (honest state)",
    liveStatus: "External Provider Pending",
    motherView: "“Find an auto to ISKCON temple.” → Live auto and cab prices are currently unavailable. I can help you try again later.",
    sonView: "Travel Requests shows: ISKCON temple · auto · Fare: Unavailable (not booked).",
    note: "Never fabricates fares or bookings. Awaits ONDC/Beckn BAP onboarding credentials."
  },
  {
    id: 5,
    title: "Music request & controls",
    liveStatus: "Live in Sakhie",
    motherView: "“Play a devotional bhajan.” → MusicPlayerCard appears with Play/Pause, Next, and Stop controls.",
    sonView: "Activity Timeline logs music action proposal (PLAY_MUSIC_CATEGORY).",
    note: "Simulated card preview here; Android uses Media3/ExoPlayer over local media."
  },
  {
    id: 6,
    title: "Emergency assistance safety",
    liveStatus: "External Provider Pending",
    motherView: "“Call my son.” → Opens Android dialer (ACTION_DIAL). Never silently places a call.",
    sonView: "Safety & Trusted Contacts logs: contact_attempted · Alert: pending_no_push_provider.",
    note: "Never claims a call connected merely because the dialer opened. Push alerts await FCM/APNs."
  }
];

interface Props {
  onExitDemo: () => void;
}

export function DemoPage({ onExitDemo }: Props) {
  const [stepIdx, setStepIdx] = useState(0);
  const [reminderDone, setReminderDone] = useState(false);

  const step = STEPS[stepIdx];
  const isFirst = stepIdx === 0;
  const isLast = stepIdx === STEPS.length - 1;

  const resetDemo = () => {
    setStepIdx(0);
    setReminderDone(false);
  };

  return (
    <div style={{ maxWidth: 980, margin: "0 auto" }}>
      <div
        className="alert alert-info row-gap"
        style={{ justifyContent: "space-between", flexWrap: "wrap", marginBottom: 20 }}
      >
        <div>
          <span className="badge badge-honey" style={{ marginRight: 8 }}>
            DEMO MODE
          </span>
          <span>
            Isolated sample family — zero real calls, bookings, reminders, or payments
            are triggered.
          </span>
        </div>
        <div className="row-gap">
          <button type="button" className="btn btn-secondary" onClick={resetDemo}>
            <RotateCcw size={15} aria-hidden="true" />
            Reset Demo
          </button>
          <button type="button" className="btn btn-secondary" onClick={onExitDemo}>
            Exit Demo
          </button>
        </div>
      </div>

      <div className="hero-greeting">
        <h1>
          Step {step.id} of {STEPS.length}: {step.title}
        </h1>
        <p>
          <span
            className={`badge ${
              step.liveStatus === "Live in Sakhie" ? "badge-sage" : "badge-honey"
            }`}
          >
            {step.liveStatus}
          </span>{" "}
          {step.note}
        </p>
      </div>

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <h2 style={{ marginTop: 0, fontFamily: "var(--font-serif)" }}>
            Mother&apos;s Android App (Preview)
          </h2>
          <p style={{ fontSize: 16, lineHeight: 1.5 }}>{step.motherView}</p>
          {step.id === 3 && (
            <button
              type="button"
              className="btn btn-primary"
              disabled={reminderDone}
              onClick={() => setReminderDone(true)}
            >
              {reminderDone ? (
                <>
                  <CheckCircle2 size={16} aria-hidden="true" />
                  Completed in Demo
                </>
              ) : (
                step.motherActionLabel
              )}
            </button>
          )}
        </div>

        <div className="card">
          <h2 style={{ marginTop: 0, fontFamily: "var(--font-serif)" }}>
            Son&apos;s Web Dashboard (Preview)
          </h2>
          {step.id === 3 ? (
            <div>
              <span
                className={`badge ${reminderDone ? "badge-sage" : "badge-honey"}`}
                style={{ marginBottom: 8 }}
              >
                {reminderDone ? "Completed" : "Scheduled"}
              </span>
              <p style={{ fontSize: 15, marginTop: 8 }}>
                {reminderDone
                  ? "Evening Tablet marked Completed by mother in this demo."
                  : step.sonView}
              </p>
            </div>
          ) : (
            <p style={{ fontSize: 15, lineHeight: 1.5 }}>{step.sonView}</p>
          )}
        </div>
      </div>

      <div className="row-gap" style={{ justifyContent: "space-between" }}>
        <button
          type="button"
          className="btn btn-secondary"
          disabled={isFirst}
          onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
        >
          <ArrowLeft size={16} aria-hidden="true" />
          Previous
        </button>

        <div className="muted" style={{ fontSize: 14 }}>
          {step.id} / {STEPS.length}
        </div>

        <button
          type="button"
          className="btn btn-primary"
          disabled={isLast}
          onClick={() => setStepIdx((i) => Math.min(STEPS.length - 1, i + 1))}
        >
          Next
          <ArrowRight size={16} aria-hidden="true" />
        </button>
      </div>
    </div>
  );
}
