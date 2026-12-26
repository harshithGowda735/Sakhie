import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { SakhieWebClient } from "../services/apiClient";
import { SafetyPage } from "../pages/SafetyPage";

describe("SafetyPage", () => {
  it("renders trusted contacts and honest alert delivery status", async () => {
    const client = new SakhieWebClient({
      baseUrl: "http://localhost:8000",
      accessToken: "jwt"
    });
    vi.spyOn(client, "listTrustedContacts").mockResolvedValue([
      {
        id: "tc-1",
        relationship_id: "rel-1",
        contact_name: "Arvind",
        relationship_label: "son",
        phone_number: "+919876543210",
        priority: 1,
        contact_type: "family",
        is_active: true,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString()
      }
    ]);
    vi.spyOn(client, "listFamilySafetyEvents").mockResolvedValue([
      {
        id: "hr-1",
        intent: "CALL_SON",
        is_urgent: false,
        status: "contact_attempted",
        source_utterance: "Call my son",
        selected_contact_id: "tc-1",
        alert_delivery_status: "pending_no_push_provider",
        confirmed_at: new Date().toISOString(),
        cancelled_at: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        events: [
          {
            id: "ev-1",
            help_request_id: "hr-1",
            event_type: "dialer_opened",
            details: "ACTION_DIAL launched",
            created_at: new Date().toISOString()
          }
        ]
      }
    ]);

    render(
      <SafetyPage
        client={client}
        relationship={{
          id: "rel-1",
          elderly_user_id: "m-1",
          elderly_name: "Lakshmi",
          caregiver_user_id: "s-1",
          caregiver_name: "Arvind",
          relationship_label: "son",
          is_primary_contact: true
        }}
      />
    );

    await waitFor(() => {
      expect(screen.getByText("Arvind")).toBeInTheDocument();
      expect(screen.getAllByText(/contact attempted/i).length).toBeGreaterThanOrEqual(2);
      expect(
        screen.getByText(/no push provider configured/i)
      ).toBeInTheDocument();
      expect(screen.getByText(/dialer opened/i)).toBeInTheDocument();
    });
  });
});
