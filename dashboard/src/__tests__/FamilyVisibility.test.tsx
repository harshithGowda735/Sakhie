import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { SakhieWebClient } from "../services/apiClient";
import { PaymentsPage } from "../pages/PaymentsPage";
import { ConversationsPage } from "../pages/ConversationsPage";

describe("Family visibility and payment safety pages", () => {
  it("renders strict payment safety notice and pending request without executing payment", async () => {
    const client = new SakhieWebClient({ baseUrl: "http://localhost:8000", userId: "son-1" });
    vi.spyOn(client, "listPaymentRequests").mockResolvedValue({
      items: [
        {
          id: "pay-1",
          relationship_id: "rel-1",
          elderly_user_id: "mother-1",
          session_id: "sess-1",
          activity_event_id: "act-1",
          source_utterance: "Pay my electricity bill",
          payee_or_description: "Electricity bill",
          amount_text: "₹850",
          status: "pending_review",
          reviewed_by_user_id: null,
          reviewed_at: null,
          decision_note: null,
          execution_note: "No payment executed. Stage 6 records payment requests for review only.",
          payment_executed: false,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString()
        }
      ],
      total: 1,
      pending_count: 1,
      limit: 40,
      offset: 0
    });

    render(
      <PaymentsPage
        client={client}
        onOpenConversation={() => {}}
        onUpdated={() => {}}
      />
    );

    expect(screen.getByText(/Strict Payment Safety:/i)).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("Electricity bill")).toBeInTheDocument();
      expect(screen.getByText("Pending review")).toBeInTheDocument();
      expect(screen.getByText(/Approve for future/i)).toBeInTheDocument();
    });
  });

  it("shows honest audio retention notice on conversations page", async () => {
    const client = new SakhieWebClient({ baseUrl: "http://localhost:8000", userId: "son-1" });
    vi.spyOn(client, "listConversations").mockResolvedValue({
      items: [
        {
          id: "sess-1",
          elderly_user_id: "mother-1",
          elderly_name: "Lakshmi Amma",
          language_code: "kn-IN",
          status: "active",
          is_mock: false,
          message_count: 2,
          latest_text: "ನಮಸ್ಕಾರ ಅಮ್ಮಾ",
          audio_retained: false,
          started_at: new Date().toISOString(),
          last_activity_at: new Date().toISOString(),
          ended_at: null
        }
      ],
      total: 1,
      limit: 30,
      offset: 0
    });

    render(
      <ConversationsPage
        client={client}
        initialSessionId={null}
        onClearInitialSession={() => {}}
      />
    );

    expect(screen.getByText(/not retained in Stage 6/i)).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("Lakshmi Amma")).toBeInTheDocument();
    });
  });
});
