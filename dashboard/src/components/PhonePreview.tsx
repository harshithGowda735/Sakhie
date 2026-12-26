import { useEffect, useState } from "react";
import { Bell, Mic, Phone, Play, Pause, Volume2 } from "lucide-react";

export type PhonePreviewState =
  | "idle"
  | "listening"
  | "speaking"
  | "reminder"
  | "story";

export type PhoneLanguage = "hi-IN" | "kn-IN" | "en-IN";

interface PhonePreviewProps {
  elderName?: string;
  familyName?: string;
  hasVoiceNote?: boolean;
  defaultState?: PhonePreviewState;
  defaultLanguage?: PhoneLanguage;
  compact?: boolean;
  autoCycle?: boolean;
}

const STATE_LABELS: Array<{ key: PhonePreviewState; label: string }> = [
  { key: "idle", label: "Idle" },
  { key: "listening", label: "Listening" },
  { key: "speaking", label: "Speaking" },
  { key: "reminder", label: "Reminder" },
  { key: "story", label: "Story offer" }
];

const COPY: Record<
  PhoneLanguage,
  {
    chip: string;
    greeting: (elder: string) => string;
    idleHint: string;
    listeningHint: string;
    speakingHint: string;
    speakingCaption: string;
    talkBtn: string;
    callBtn: (family: string) => string;
    noteTitle: (family: string) => string;
    noteMeta: string;
    aiBadge: string;
    reminderTitle: string;
    reminderTaken: string;
    reminderLater: string;
    storyQuestion: (family: string) => string;
    yes: string;
    no: string;
  }
> = {
  "hi-IN": {
    chip: "हिंदी",
    greeting: (elder) => `Namaste, ${elder}`,
    idleHint: "Button dabaiye aur boliye",
    listeningHint: "Sun rahi hoon…",
    speakingHint: "Bol rahi hoon…",
    speakingCaption: "Aapka din kaisa chal raha hai?",
    talkBtn: "Baat karein",
    callBtn: (family) => `${family} ko call karein`,
    noteTitle: (family) => `${family} ka voice note`,
    noteMeta: "Naya · Sunne ke liye dabayein",
    aiBadge: "AI awaaz · Sakhie",
    reminderTitle: "Dawai ka samay",
    reminderTaken: "Haan, le li",
    reminderLater: "Baad mein",
    storyQuestion: (family) => `Ye ending ${family} ke liye bachayein?`,
    yes: "Haan",
    no: "Nahi"
  },
  "kn-IN": {
    chip: "ಕನ್ನಡ",
    greeting: (elder) => `ನಮಸ್ಕಾರ, ${elder}`,
    idleHint: "ಬಟನ್ ಒತ್ತಿ ಮಾತನಾಡಿ",
    listeningHint: "ಕೇಳುತ್ತಿದ್ದೇನೆ…",
    speakingHint: "ಮಾತನಾಡುತ್ತಿದ್ದೇನೆ…",
    speakingCaption: "ಇವತ್ತು ನಿಮ್ಮ ದಿನ ಹೇಗಿತ್ತು?",
    talkBtn: "ಮಾತನಾಡಿ",
    callBtn: (family) => `${family} ಅವರಿಗೆ ಕರೆ ಮಾಡಿ`,
    noteTitle: (family) => `${family} ಧ್ವನಿ ಸಂದೇಶ`,
    noteMeta: "ಹೊಸದು · ಕೇಳಲು ಒತ್ತಿ",
    aiBadge: "AI ಧ್ವನಿ · Sakhie",
    reminderTitle: "ಔಷಧಿ ಸಮಯ",
    reminderTaken: "ಹೌದು, ತೆಗೆದುಕೊಂಡೆ",
    reminderLater: "ನಂತರ",
    storyQuestion: (family) => `ಈ ಕಥೆಯ ಕೊನೆಯನ್ನು ${family} ಅವರಿಗೆ ಉಳಿಸೋಣವಾ?`,
    yes: "ಹೌದು",
    no: "ಬೇಡ"
  },
  "en-IN": {
    chip: "English",
    greeting: (elder) => `Hello, ${elder}`,
    idleHint: "Tap the button and speak",
    listeningHint: "Listening…",
    speakingHint: "Speaking…",
    speakingCaption: "How has your day been today?",
    talkBtn: "Talk now",
    callBtn: (family) => `Call ${family}`,
    noteTitle: (family) => `Voice note from ${family}`,
    noteMeta: "New · Tap to listen",
    aiBadge: "AI voice · Sakhie",
    reminderTitle: "Medicine time",
    reminderTaken: "Yes, said taken",
    reminderLater: "Later",
    storyQuestion: (family) => `Save this ending for ${family}?`,
    yes: "Yes",
    no: "No"
  }
};

export function PhonePreview({
  elderName = "Amma",
  familyName = "Arvind",
  hasVoiceNote = true,
  defaultState = "idle",
  defaultLanguage = "hi-IN",
  compact = false,
  autoCycle = false
}: PhonePreviewProps) {
  const [state, setState] = useState<PhonePreviewState>(defaultState);
  const [lang, setLang] = useState<PhoneLanguage>(defaultLanguage);
  const [playingNote, setPlayingNote] = useState(false);

  useEffect(() => {
    if (!autoCycle) return;
    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced) return;

    const order: PhonePreviewState[] = ["idle", "listening", "speaking", "reminder", "story"];
    const timer = window.setInterval(() => {
      setState((prev) => {
        const nextIdx = (order.indexOf(prev) + 1) % order.length;
        return order[nextIdx];
      });
    }, 3000);
    return () => window.clearInterval(timer);
  }, [autoCycle]);

  const c = COPY[lang];

  const cycleLanguage = () => {
    setLang((prev) =>
      prev === "hi-IN" ? "kn-IN" : prev === "kn-IN" ? "en-IN" : "hi-IN"
    );
  };

  const phoneDevice = (
    <div className="pp-device" role="region" aria-label="Simulated elder Android phone screen">
      <div className="pp-notch">
        <div className="pp-notch-pill" />
      </div>

      <div key={`${state}-${lang}`} className="pp-screen pp-fade-in">
        {/* Top row: Brand + interactive Language chip */}
        <div className="pp-header">
          <span className="pp-brand">Sakhie</span>
          <button
            type="button"
            className="pp-lang-chip"
            onClick={cycleLanguage}
            title="Change phone language"
          >
            {c.chip}
          </button>
        </div>

        {/* State content */}
        {(state === "idle" || state === "listening") && (
          <div className="pp-content">
            <div className="pp-greeting-block">
              <p className="pp-greeting">{c.greeting(elderName)}</p>
              <p className="pp-hint">
                {state === "listening" ? c.listeningHint : c.idleHint}
              </p>
            </div>

            <button
              type="button"
              className={`pp-talk-circle ${state === "listening" ? "listening" : ""}`}
              onClick={() =>
                setState((prev) => (prev === "listening" ? "idle" : "listening"))
              }
            >
              <Mic size={36} aria-hidden="true" />
              <span>{c.talkBtn}</span>
            </button>

            <button
              type="button"
              className="pp-call-btn"
              onClick={() => setState("idle")}
            >
              <Phone size={20} aria-hidden="true" />
              <span>{c.callBtn(familyName)}</span>
            </button>

            {hasVoiceNote && (
              <div className="pp-note-card">
                <Volume2 size={20} color="#2F6B22" style={{ flexShrink: 0 }} aria-hidden="true" />
                <div style={{ flex: 1, minWidth: 0 }}>
                  <strong className="pp-note-title">{c.noteTitle(familyName)}</strong>
                  <span className="pp-note-meta">{c.noteMeta}</span>
                </div>
                <button
                  type="button"
                  className="pp-note-play"
                  aria-label={playingNote ? "Pause voice note" : "Play voice note"}
                  onClick={() => setPlayingNote((p) => !p)}
                >
                  {playingNote ? <Pause size={18} /> : <Play size={18} />}
                </button>
              </div>
            )}
          </div>
        )}

        {state === "speaking" && (
          <div className="pp-content pp-center">
            <div className="pp-talk-circle speaking">
              <Volume2 size={36} aria-hidden="true" />
              <span>{c.speakingHint}</span>
            </div>
            <p className="pp-caption">&ldquo;{c.speakingCaption}&rdquo;</p>
            <span className="pp-ai-badge">{c.aiBadge}</span>
          </div>
        )}

        {state === "reminder" && (
          <div className="pp-content pp-center">
            <Bell size={40} color="#8A5A00" aria-hidden="true" />
            <p className="pp-greeting" style={{ textAlign: "center" }}>
              {c.reminderTitle}
            </p>
            <p className="pp-hint" style={{ textAlign: "center" }}>
              8:00 AM
            </p>
            <button
              type="button"
              className="pp-big-action pp-action-primary"
              onClick={() => setState("idle")}
            >
              {c.reminderTaken}
            </button>
            <button
              type="button"
              className="pp-big-action pp-action-secondary"
              onClick={() => setState("idle")}
            >
              {c.reminderLater}
            </button>
          </div>
        )}

        {state === "story" && (
          <div className="pp-content pp-center">
            <p className="pp-greeting" style={{ textAlign: "center" }}>
              {c.storyQuestion(familyName)}
            </p>
            <div className="pp-equal-row">
              <button
                type="button"
                className="pp-big-action pp-action-primary"
                style={{ flex: 1 }}
                onClick={() => setState("idle")}
              >
                {c.yes}
              </button>
              <button
                type="button"
                className="pp-big-action pp-action-secondary"
                style={{ flex: 1 }}
                onClick={() => setState("idle")}
              >
                {c.no}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );

  if (compact) {
    return (
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 12 }}>
        {phoneDevice}
        <div
          className="phone-state-buttons"
          style={{ justifyContent: "center" }}
          role="group"
          aria-label="Preview phone state"
        >
          {STATE_LABELS.map((item) => (
            <button
              key={item.key}
              type="button"
              className={state === item.key ? "landing-btn-primary" : "landing-btn-secondary"}
              style={{ padding: "6px 14px", fontSize: 13 }}
              aria-pressed={state === item.key}
              onClick={() => setState(item.key)}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <section className="phone-preview-card" aria-label={`What ${elderName} sees`}>
      <div className="phone-preview-controls">
        <span className="badge badge-honey">Preview</span>
        <h2 style={{ fontFamily: "var(--font-serif)", fontSize: 28, margin: "10px 0 8px" }}>
          What {elderName} sees
        </h2>
        <p className="muted" style={{ margin: "0 0 20px", fontSize: 15 }}>
          One calm screen with large buttons and no confusing menus. Switch states
          or tap the language chip inside the phone to preview every language.
        </p>

        <div
          className="phone-state-buttons"
          role="group"
          aria-label="Preview phone state"
        >
          {STATE_LABELS.map((item) => (
            <button
              key={item.key}
              type="button"
              className={`btn ${state === item.key ? "btn-primary" : "btn-secondary"}`}
              aria-pressed={state === item.key}
              onClick={() => setState(item.key)}
            >
              {item.label}
            </button>
          ))}
        </div>

        <p className="muted" style={{ fontSize: 13, marginTop: 16 }}>
          Simulated preview — not connected to the live phone.
        </p>
      </div>

      <div className="phone-preview-stage">{phoneDevice}</div>
    </section>
  );
}
