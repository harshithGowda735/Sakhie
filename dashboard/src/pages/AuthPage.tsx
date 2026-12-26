import { useState } from "react";
import { SakhieWebClient } from "../services/apiClient";
import type { AuthTokenResponse } from "../types/api";

interface Props {
  baseUrl: string;
  onAuthenticated: (tokens: AuthTokenResponse) => void;
  onUseDevMode?: () => void;
}

export function AuthPage({ baseUrl, onAuthenticated, onUseDevMode }: Props) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const client = new SakhieWebClient({ baseUrl });
    try {
      const resp =
        mode === "register"
          ? await client.register({
              name,
              email,
              password,
              role: "caregiver",
              preferred_language: "en-IN"
            })
          : await client.login(email, password);
      onAuthenticated(resp);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Authentication failed. Please try again."
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ maxWidth: 460, margin: "40px auto" }}>
      <div className="hero-greeting" style={{ textAlign: "center" }}>
        <h1>Sakhie Family Portal</h1>
        <p>
          Sign in to send genuine voice messages and connect securely with your mother.
        </p>
      </div>

      <div className="card">
        <div className="row-gap" style={{ marginBottom: 18 }}>
          <button
            type="button"
            className={`btn ${mode === "login" ? "btn-primary" : "btn-secondary"}`}
            style={{ flex: 1 }}
            onClick={() => {
              setMode("login");
              setError(null);
            }}
          >
            Sign in
          </button>
          <button
            type="button"
            className={`btn ${mode === "register" ? "btn-primary" : "btn-secondary"}`}
            style={{ flex: 1 }}
            onClick={() => {
              setMode("register");
              setError(null);
            }}
          >
            Create account
          </button>
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        <form onSubmit={(e) => void handleSubmit(e)}>
          {mode === "register" && (
            <div className="field">
              <label htmlFor="auth-name">Your name</label>
              <input
                id="auth-name"
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Arvind"
              />
            </div>
          )}

          <div className="field">
            <label htmlFor="auth-email">Email</label>
            <input
              id="auth-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="arvind@example.com"
            />
          </div>

          <div className="field">
            <label htmlFor="auth-password">Password</label>
            <input
              id="auth-password"
              type="password"
              required
              minLength={mode === "register" ? 8 : 1}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={mode === "register" ? "At least 8 characters" : "Your password"}
            />
          </div>

          <button
            type="submit"
            className="btn btn-primary btn-lg"
            style={{ width: "100%" }}
            disabled={busy}
          >
            {busy
              ? "Please wait..."
              : mode === "register"
                ? "Create son account"
                : "Sign in"}
          </button>
        </form>

        {onUseDevMode && (
          <div style={{ marginTop: 18, textAlign: "center" }}>
            <button
              type="button"
              className="btn btn-secondary"
              style={{ fontSize: 13 }}
              onClick={onUseDevMode}
            >
              Local developer mode (X-User-Id)
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
