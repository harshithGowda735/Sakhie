# Sakhie — Stage 13 Interactive Product Demo (`/demo`)

The `/demo` experience lets evaluators, judges, and visitors explore the full mother-and-son Sakhie workflow without a physical phone, API keys, or real user accounts.

## Strict Isolation Guarantees

- **100% client-side sample state:** Zero requests are sent to real backend family, reminder, travel, payment, or emergency endpoints.
- **No real side effects:** Never books rides, never places calls, never sends real notifications, never executes payments.
- **Prominent DEMO labeling:** Every step displays a clear `DEMO` badge and distinguishes **Live in Sakhie** capabilities from **Simulated for Demo** sample data.
- **Resettable:** Clicking **Reset Demo** restores the initial state immediately.

## Guided 6-Step Walkthrough

1. **Mother speaks to Sakhie** (Kannada / English transcript example).
2. **Sakhie responds with speech** (Sarvam STT → Chat → TTS pipeline explained).
3. **Son-managed reminder & completion** (interactive **Mark Completed** button flips the son's dashboard status from `Scheduled` to `Completed`).
4. **Travel fare request** (honest **Unavailable** status until ONDC/Beckn BAP credentials are configured).
5. **Music playback request** (Android local media playback card preview).
6. **Emergency assistance** (`ACTION_DIAL` opens dialer → `contact_attempted`, never claims call connected; push `pending_no_push_provider`).
