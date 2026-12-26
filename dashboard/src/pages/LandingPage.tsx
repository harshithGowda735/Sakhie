import { useEffect, useRef, useState } from "react";
import { motion, useInView, useScroll, useTransform } from "framer-motion";
import {
  ArrowRight,
  ExternalLink,
  HeartHandshake,
  Lock,
  Mic,
  PhoneCall,
  QrCode,
  ShieldCheck,
  Sparkles,
  Volume2
} from "lucide-react";
import { PhonePreview } from "../components/PhonePreview";

interface Props {
  onStartSetup: () => void;
  onOpenDashboard: () => void;
}

const HERO_QUOTES = [
  "So they call each other.",
  "Her voice. Her phone. Her independence.",
  "Miles apart, one voice away.",
  "She has stories. We help you listen.",
  "Warmth, not another menu."
];

function CountUpStat({
  target,
  suffix = "",
  decimals = 0
}: {
  target: number;
  suffix?: string;
  decimals?: number;
}) {
  const ref = useRef<HTMLSpanElement | null>(null);
  const inView = useInView(ref, { once: true, amount: 0.2 });
  const [val, setVal] = useState(target);

  useEffect(() => {
    if (!inView) return;
    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced) {
      setVal(target);
      return;
    }
    const start = performance.now();
    const duration = 650;
    let raf = 0;
    const tick = (now: number) => {
      const p = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      setVal(target * eased);
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    setVal(0);
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [inView, target]);

  return (
    <span ref={ref}>
      {decimals > 0 ? val.toFixed(decimals) : Math.round(val)}
      {suffix}
    </span>
  );
}

const STORY_STEPS = [
  { num: "01", caption: "Create your invite. Get a QR.", detail: "Laptop shows a single-use, expiring QR code." },
  { num: "02", caption: "Scan. Explicit consent.", detail: "Mother scans on Android and chooses exactly what to share." },
  { num: "03", caption: "They talk naturally.", detail: "“मेरा बेटा कहाँ रहता है?” — “Where does my son live?”" },
  { num: "04", caption: "Genuine voice notes.", detail: "Son sends his real voice — never cloned, never faked." },
  { num: "05", caption: "Now they call each other.", detail: "Sakhie brings families closer instead of replacing real calls." }
];

function GrandmotherPhoneMockup() {
  return (
    <>
      <div className="phone-notch">
        <div className="phone-notch-pill" />
      </div>
      <div className="phone-screen-body">
        <div className="phone-header">
          <span className="phone-brand">Sakhie</span>
          <span className="phone-lang-pill">ಕನ್ನಡ</span>
        </div>

        <div>
          <p className="phone-greeting">Namaste, Amma</p>
          <p style={{ margin: "2px 0 0", fontSize: 10, color: "#55605A" }}>
            “Sun rahi hoon...”
          </p>
        </div>

        <div className="phone-talk-btn">
          <Mic size={22} aria-hidden="true" />
          <span>Baat karein</span>
        </div>

        <div className="phone-note-card">
          <Volume2 size={15} color="#2F6B22" style={{ flexShrink: 0 }} aria-hidden="true" />
          <div>
            <strong style={{ display: "block", fontSize: 10 }}>Arvind&apos;s voice note</strong>
            <span style={{ fontSize: 9, color: "#55605A" }}>New · Tap to listen</span>
          </div>
        </div>

        <span className="phone-ai-badge">AI awaaz · Not your son</span>
      </div>
      <div className="phone-bottom-bar">
        <span style={{ color: "#2F6B22", fontWeight: 700 }}>Talk</span>
        <span>Messages</span>
        <span>Family</span>
      </div>
    </>
  );
}

function SonLaptopMockup() {
  return (
    <>
      <div className="device-laptop-bar">
        <span>Sakhie Family Portal · Preview</span>
        <span>localhost:5173</span>
      </div>
      <div className="device-laptop-body">
        <div className="device-laptop-side">
          <strong style={{ fontFamily: "var(--font-pixel)", color: "#2F6B22", fontSize: 12 }}>
            Sakhie
          </strong>
          <span>Today</span>
          <span style={{ color: "#2F6B22", fontWeight: 600 }}>Connection</span>
          <span>Record</span>
          <span>Payments</span>
        </div>
        <div className="device-laptop-main">
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div style={{ background: "#fff", border: "1px solid #E2E1D6", borderRadius: 8, padding: 8 }}>
              <QrCode size={62} color="#16201A" aria-hidden="true" />
            </div>
            <div>
              <strong style={{ fontSize: 13, display: "block" }}>Invite Mother</strong>
              <span style={{ fontSize: 10, color: "#55605A", display: "block", marginTop: 2 }}>
                Single-use · 15m expiry
              </span>
              <span style={{ display: "inline-block", marginTop: 6, background: "#FAF2E0", color: "#8A5A00", padding: "2px 8px", borderRadius: 999, fontSize: 9, fontWeight: 600 }}>
                Waiting for acceptance
              </span>
            </div>
          </div>
          <p style={{ margin: 0, fontSize: 10, color: "#55605A" }}>
            Only your mother can approve sharing permissions.
          </p>
        </div>
      </div>
    </>
  );
}

function ScrollStorySection() {
  const trackRef = useRef<HTMLDivElement | null>(null);
  const { scrollYProgress } = useScroll({
    target: trackRef,
    offset: ["start start", "end end"]
  });

  const [stepIdx, setStepIdx] = useState(0);
  useEffect(() => {
    return scrollYProgress.on("change", (v) => {
      const next =
        v < 0.2 ? 0 : v < 0.42 ? 1 : v < 0.64 ? 2 : v < 0.84 ? 3 : 4;
      setStepIdx((prev) => (prev === next ? prev : next));
    });
  }, [scrollYProgress]);

  // Spacious hold plateaus so each step pauses gently instead of colliding
  const laptopX = useTransform(
    scrollYProgress,
    [0, 0.14, 0.22, 0.34, 0.46, 0.56, 0.68, 0.78, 1],
    [160, 0, 0, 175, 175, 250, 175, 175, 175]
  );
  const laptopOpacity = useTransform(
    scrollYProgress,
    [0, 0.44, 0.54, 0.62, 0.72, 1],
    [1, 1, 0.22, 0.22, 1, 1]
  );
  const phoneX = useTransform(
    scrollYProgress,
    [0.16, 0.32, 0.44, 0.54, 0.64, 0.74, 1],
    [-360, -265, -265, 0, 0, -265, -265]
  );
  const phoneScale = useTransform(
    scrollYProgress,
    [0.44, 0.54, 0.64, 0.74, 1],
    [0.94, 1.04, 1.04, 0.94, 0.94]
  );
  const phoneOpacity = useTransform(
    scrollYProgress,
    [0.14, 0.26, 1],
    [0, 1, 1]
  );
  const scanOpacity = useTransform(
    scrollYProgress,
    [0.28, 0.34, 0.41],
    [0, 1, 0]
  );
  const flyX = useTransform(scrollYProgress, [0.66, 0.8], [-115, 115]);
  const flyY = useTransform(scrollYProgress, [0.66, 0.73, 0.8], [0, -76, -10]);
  const flyOpacity = useTransform(
    scrollYProgress,
    [0.64, 0.68, 0.79, 0.83],
    [0, 1, 1, 0]
  );
  const callLineOpacity = useTransform(scrollYProgress, [0.85, 0.92], [0, 1]);

  return (
    <section id="how-it-works" className="landing-section" style={{ paddingBottom: 0 }}>
      <div className="landing-container" style={{ marginBottom: 16 }}>
        <h2 className="landing-h2">How it works</h2>
        <p className="landing-lead" style={{ marginBottom: 0 }}>
          Scroll to see how your mother opens Sakhie on her phone and connects safely with you.
        </p>
      </div>

      {/* Desktop pinned scroll-driven stage */}
      <div ref={trackRef} className="scroll-story-track">
        <div className="scroll-story-sticky">
          <div className="scroll-stage">
            <motion.div
              className="device-laptop"
              style={{ x: laptopX, opacity: laptopOpacity }}
            >
              <SonLaptopMockup />
            </motion.div>

            <motion.div
              className="device-phone"
              style={{ x: phoneX, scale: phoneScale, opacity: phoneOpacity }}
            >
              <GrandmotherPhoneMockup />
              <motion.div className="scan-line" style={{ opacity: scanOpacity }} />
            </motion.div>

            <motion.div
              className="story-fly-card"
              style={{ x: flyX, y: flyY, opacity: flyOpacity }}
            >
              <Volume2 size={14} color="#7AC142" style={{ verticalAlign: "-2px", marginRight: 6 }} />
              Genuine voice note delivered
            </motion.div>

            <motion.div
              className="call-line-svg"
              style={{
                opacity: callLineOpacity,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                gap: 8
              }}
            >
              <span style={{ flex: 1, height: 2, background: "#7AC142" }} />
              <PhoneCall size={22} color="#7AC142" aria-hidden="true" />
              <span style={{ flex: 1, height: 2, background: "#7AC142" }} />
            </motion.div>
          </div>

          <div className="story-caption-bar">
            <span className="landing-step-num" style={{ display: "block", marginBottom: 4 }}>
              Step {STORY_STEPS[stepIdx].num} / 05
            </span>
            <p className="story-caption-text">{STORY_STEPS[stepIdx].caption}</p>
            <p className="muted" style={{ margin: "6px 0 0", fontSize: 15, color: "var(--dark-muted)" }}>
              {STORY_STEPS[stepIdx].detail}
            </p>
          </div>
        </div>
      </div>

      {/* Mobile / reduced-motion static stack */}
      <div className="landing-container story-mobile-stack" style={{ paddingBottom: 48 }}>
        <div style={{ display: "flex", justifyContent: "center", marginBottom: 12 }}>
          <div className="device-phone" style={{ position: "relative" }}>
            <GrandmotherPhoneMockup />
          </div>
        </div>
        {STORY_STEPS.map((s) => (
          <div key={s.num} className="landing-card">
            <div className="landing-step-num">Step {s.num}</div>
            <h3 style={{ margin: "0 0 6px", fontSize: 18 }}>{s.caption}</h3>
            <p style={{ margin: 0, color: "var(--dark-muted)", fontSize: 14 }}>{s.detail}</p>
          </div>
        ))}
      </div>
    </section>
  );
}

export function LandingPage({ onStartSetup, onOpenDashboard }: Props) {
  const [quoteIdx, setQuoteIdx] = useState(0);
  const [typed, setTyped] = useState(HERO_QUOTES[0]);
  const [doneTyping, setDoneTyping] = useState(true);

  useEffect(() => {
    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    const currentQuote = HERO_QUOTES[quoteIdx];
    if (prefersReduced) {
      setTyped(currentQuote);
      setDoneTyping(true);
      return;
    }

    setTyped("");
    setDoneTyping(false);
    const start = performance.now();
    const charMs = 52;
    let lastCount = -1;
    let raf = 0;
    let pauseTimer: number | undefined;

    const tick = (now: number) => {
      const count = Math.min(
        currentQuote.length,
        Math.floor((now - start) / charMs)
      );
      if (count !== lastCount) {
        lastCount = count;
        setTyped(currentQuote.slice(0, count));
      }
      if (count < currentQuote.length) {
        raf = requestAnimationFrame(tick);
      } else {
        setDoneTyping(true);
        pauseTimer = window.setTimeout(() => {
          setQuoteIdx((prev) => (prev + 1) % HERO_QUOTES.length);
        }, 2600);
      }
    };
    raf = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(raf);
      if (pauseTimer !== undefined) window.clearTimeout(pauseTimer);
    };
  }, [quoteIdx]);

  return (
    <div className="landing-root">
      {/* 1. Nav */}
      <header className="landing-nav">
        <div className="landing-nav-inner">
          <button
            className="landing-logo"
            onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
          >
            Sakhie
          </button>
          <nav className="landing-nav-links" aria-label="Landing navigation">
            <a className="landing-link" href="#how-it-works">How it works</a>
            <a className="landing-link" href="#sarvam">Sarvam AI</a>
            <a className="landing-link" href="#safety">Safety</a>
            <button className="landing-btn-primary" onClick={onStartSetup}>
              Set up your family
            </button>
          </nav>
        </div>
      </header>

      {/* 2. Hero */}
      <section className="landing-section">
        <div className="landing-container landing-hero">
          <div>
            <p
              style={{
                fontSize: 15,
                color: "var(--dark-warning)",
                margin: "0 0 12px",
                fontWeight: 500
              }}
            >
              &ldquo;Beta, yeh phone mujhse nahi chalta.&rdquo;
            </p>
            <h1 className="landing-h1" style={{ minHeight: "2.25em" }}>
              {typed}
              {!doneTyping && <span className="landing-cursor" aria-hidden="true" />}
            </h1>
            <p className="landing-lead">
              Sakhie keeps your mother company through natural voice conversations in
              her own language, delivers your genuine voice recordings, and gives you
              a reason to call.
            </p>
            <div className="row-gap">
              <button className="landing-btn-primary" onClick={onStartSetup}>
                Set up your family
                <ArrowRight size={16} aria-hidden="true" />
              </button>
              <button className="landing-btn-secondary" onClick={onOpenDashboard}>
                Open portal
              </button>
            </div>
          </div>

          {/* Interactive Sakhie phone preview right on the landing page */}
          <PhonePreview
            elderName="Amma"
            familyName="Beta"
            hasVoiceNote={true}
            compact={true}
            autoCycle={true}
          />
        </div>
      </section>

      {/* 3. Problem in numbers + Emotional hook for judges */}
      <section className="landing-section">
        <div className="landing-container">
          <h2 className="landing-h2">They have stories. Who is listening?</h2>

          <div className="emotional-callout">
            <p style={{ margin: 0, fontSize: 18, color: "var(--dark-text)", lineHeight: 1.5 }}>
              Every grandmother struggles to keep up with every feature on a smartphone —
              honestly, sometimes even <em>we</em> forget where things are hidden.
            </p>
            <p style={{ margin: "6px 0 0", fontSize: 14, color: "var(--dark-muted)" }}>
              Technology should adapt to her voice, not ask her to memorize another menu.
            </p>
          </div>

          <div className="landing-grid-3">
            <div className="landing-card">
              <div className="stat-num-big">
                <CountUpStat target={149} suffix=" million" />
              </div>
              <p style={{ margin: "0 0 10px", color: "var(--dark-muted)", fontSize: 14 }}>
                Indians aged 60 and above (2022)
              </p>
              <a
                className="code-link"
                href="https://india.unfpa.org/sites/default/files/pub-pdf/iar_2023_rgb_web.pdf"
                target="_blank"
                rel="noreferrer"
              >
                UNFPA India Ageing Report 2023 <ExternalLink size={12} />
              </a>
            </div>

            <div className="landing-card">
              <div className="stat-num-big">
                <CountUpStat target={347} suffix=" million" />
              </div>
              <p style={{ margin: "0 0 10px", color: "var(--dark-muted)", fontSize: 14 }}>
                Indians aged 60 and above projected by 2050
              </p>
              <a
                className="code-link"
                href="https://india.unfpa.org/sites/default/files/pub-pdf/iar_2023_rgb_web.pdf"
                target="_blank"
                rel="noreferrer"
              >
                UNFPA India Ageing Report 2023 <ExternalLink size={12} />
              </a>
            </div>

            <div className="landing-card">
              <div className="stat-num-big">
                <CountUpStat target={20.5} decimals={1} suffix="%" /> &amp;{" "}
                <CountUpStat target={13.3} decimals={1} suffix="%" />
              </div>
              <p style={{ margin: "0 0 10px", color: "var(--dark-muted)", fontSize: 14 }}>
                moderate and severe loneliness among 72,262 adults aged 45 and older (2017–18)
              </p>
              <a
                className="code-link"
                href="https://pmc.ncbi.nlm.nih.gov/articles/PMC8511338"
                target="_blank"
                rel="noreferrer"
              >
                Study PMC8511338 <ExternalLink size={12} />
              </a>
            </div>
          </div>
        </div>
      </section>

      {/* 4. Scroll Story */}
      <ScrollStorySection />

      {/* 5. Built with Sarvam */}
      <section id="sarvam" className="landing-section">
        <div className="landing-container">
          <h2 className="landing-h2">Built with Sarvam</h2>
          <p className="landing-lead">
            Sakhie pairs Sarvam&apos;s Indian-language voice pipeline with strict application-side safety and consent checks.
          </p>
          <div className="landing-grid-3">
            <div className="landing-card">
              <strong style={{ color: "var(--dark-primary)" }}>Saaras v4</strong>
              <p style={{ margin: "6px 0 0", color: "var(--dark-muted)", fontSize: 14 }}>
                Speech-to-text transcription and language detection for Kannada, Hindi, and English.
              </p>
            </div>
            <div className="landing-card">
              <strong style={{ color: "var(--dark-primary)" }}>Sarvam 105B Conversations</strong>
              <p style={{ margin: "6px 0 0", color: "var(--dark-muted)", fontSize: 14 }}>
                Generates warm, respectful, context-aware conversational responses.
              </p>
            </div>
            <div className="landing-card">
              <strong style={{ color: "var(--dark-primary)" }}>Bulbul v3</strong>
              <p style={{ margin: "6px 0 0", color: "var(--dark-muted)", fontSize: 14 }}>
                Synthesizes clear spoken replies (verified live for Kannada with <code>rupali</code> at 24 kHz).
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* 6. Safety */}
      <section id="safety" className="landing-section">
        <div className="landing-container">
          <h2 className="landing-h2">Safety boundaries</h2>
          <div className="landing-grid-2" style={{ marginTop: 24 }}>
            <div className="landing-card" style={{ display: "flex", gap: 12 }}>
              <ShieldCheck size={20} color="#7AC142" style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>Always says it is an AI.</strong>
                <p style={{ margin: "4px 0 0", color: "var(--dark-muted)", fontSize: 14 }}>
                  Transparent companion — never impersonates a son, daughter, or family member.
                </p>
              </div>
            </div>
            <div className="landing-card" style={{ display: "flex", gap: 12 }}>
              <Lock size={20} color="#7AC142" style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>Never executes payments.</strong>
                <p style={{ margin: "4px 0 0", color: "var(--dark-muted)", fontSize: 14 }}>
                  Voice commands cannot trigger UPI, bank, or card transactions.
                </p>
              </div>
            </div>
            <div className="landing-card" style={{ display: "flex", gap: 12 }}>
              <HeartHandshake size={20} color="#7AC142" style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>Consent can be withdrawn anytime.</strong>
                <p style={{ margin: "4px 0 0", color: "var(--dark-muted)", fontSize: 14 }}>
                  Revoking a permission or connection blocks access immediately in FastAPI.
                </p>
              </div>
            </div>
            <div className="landing-card" style={{ display: "flex", gap: 12 }}>
              <Sparkles size={20} color="#7AC142" style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>No medical advice.</strong>
                <p style={{ margin: "4px 0 0", color: "var(--dark-muted)", fontSize: 14 }}>
                  Never diagnoses or tells anyone to change, skip, or double medication.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 8. Footer */}
      <footer className="landing-footer">
        <div className="landing-container row-gap" style={{ justifyContent: "space-between" }}>
          <div className="row-gap">
            <a
              className="landing-link"
              href="https://github.com/harshithGowda735/Sakhie"
              target="_blank"
              rel="noreferrer"
            >
              GitHub
            </a>
            <span>·</span>
            <span>Sakhie is not a medical or emergency service.</span>
          </div>
          <button
            className="landing-btn-secondary"
            style={{ padding: "8px 16px", fontSize: 13 }}
            onClick={onStartSetup}
          >
            Set up your family
          </button>
        </div>
      </footer>
    </div>
  );
}
