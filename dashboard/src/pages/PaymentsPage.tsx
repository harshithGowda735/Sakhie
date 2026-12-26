import { useCallback, useEffect, useState } from "react";
import type { SakhieWebClient } from "../services/apiClient";
import type {
  PaymentDecision,
  PaymentRequestStatus,
  PaymentRequestsPage
} from "../types/api";

interface Props {
  client: SakhieWebClient;
  onOpenConversation: (sessionId: string) => void;
  onUpdated: () => void;
}

function statusLabel(status: PaymentRequestStatus): string {
  if (status === "pending_review") return "Pending review";
  if (status === "approved_for_future") return "Approved for future processing";
  if (status === "rejected") return "Rejected";
  return "Cancelled";
}

function statusBadgeClass(status: PaymentRequestStatus): string {
  if (status === "pending_review") return "badge-honey";
  if (status === "approved_for_future") return "badge-sage";
  if (status === "rejected") return "badge-danger";
  return "badge-muted";
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
}

export function PaymentsPage({
  client,
  onOpenConversation,
  onUpdated
}: Props) {
  const [page, setPage] = useState<PaymentRequestsPage | null>(null);
  const [loading, setLoading] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await client.listPaymentRequests();
      setPage(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not load payment requests."
      );
    } finally {
      setLoading(false);
    }
  }, [client]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleDecision = async (requestId: string, decision: PaymentDecision) => {
    setBusyId(requestId);
    setError(null);
    setNotice(null);
    try {
      const updated = await client.decidePaymentRequest(requestId, decision);
      setNotice(updated.execution_note || "Decision saved. No payment was executed.");
      await load();
      onUpdated();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not update payment request."
      );
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div>
      <div className="hero-greeting">
        <h1>Payment Safety Requests</h1>
        <p>
          Review payment requests detected from your mother&apos;s conversations.
        </p>
      </div>

      <div className="alert alert-error" role="alert">
        <strong>Strict Payment Safety:</strong> Sakhie never executes UPI, bank, or
        card payments automatically from voice commands. Approving a request here
        records it as <em>Approved for future processing</em> only —{" "}
        <strong>no financial transaction is executed</strong>.
      </div>

      {notice && <div className="alert alert-success">{notice}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 16 }}>
          <h2 style={{ margin: 0, fontFamily: "var(--font-serif)" }}>
            Requests ({page?.pending_count ?? 0} pending review)
          </h2>
          <button className="btn btn-secondary" onClick={() => void load()}>
            Refresh
          </button>
        </div>

        {loading ? (
          <p className="muted">Loading payment requests...</p>
        ) : !page || page.items.length === 0 ? (
          <p className="muted">No payment requests have been recorded.</p>
        ) : (
          <div className="message-list">
            {page.items.map((req) => (
              <div key={req.id} className="stat-card">
                <div
                  className="row-gap"
                  style={{ justifyContent: "space-between", marginBottom: 8 }}
                >
                  <div className="row-gap">
                    <strong>{req.payee_or_description}</strong>
                    {req.amount_text && (
                      <span className="badge badge-muted">{req.amount_text}</span>
                    )}
                  </div>
                  <span className={`badge ${statusBadgeClass(req.status)}`}>
                    {statusLabel(req.status)}
                  </span>
                </div>

                <div className="muted" style={{ fontSize: 13 }}>
                  Mother said: &ldquo;{req.source_utterance}&rdquo;
                </div>
                <div className="muted" style={{ fontSize: 12, marginTop: 4 }}>
                  Recorded {formatDate(req.created_at)} · Payment executed:{" "}
                  <strong>{req.payment_executed ? "Yes" : "No"}</strong>
                </div>
                {req.execution_note && (
                  <p className="muted" style={{ fontSize: 12, margin: "6px 0 10px" }}>
                    {req.execution_note}
                  </p>
                )}

                <div className="row-gap">
                  {req.status === "pending_review" && (
                    <>
                      <button
                        className="btn btn-sage"
                        disabled={busyId === req.id}
                        onClick={() =>
                          void handleDecision(req.id, "approved_for_future")
                        }
                      >
                        Approve for future
                      </button>
                      <button
                        className="btn btn-danger"
                        disabled={busyId === req.id}
                        onClick={() => void handleDecision(req.id, "rejected")}
                      >
                        Reject
                      </button>
                      <button
                        className="btn btn-secondary"
                        disabled={busyId === req.id}
                        onClick={() => void handleDecision(req.id, "cancelled")}
                      >
                        Cancel
                      </button>
                    </>
                  )}
                  {req.session_id && (
                    <button
                      className="btn btn-secondary"
                      onClick={() => onOpenConversation(req.session_id!)}
                    >
                      View conversation
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
