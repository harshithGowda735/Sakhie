import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { SakhieWebClient } from "../services/apiClient";
import { ActivityPage } from "../pages/ActivityPage";

describe("ActivityPage travel requests", () => {
  it("renders travel requests with honest unavailable fare and non-booked status", async () => {
    const client = new SakhieWebClient({
      baseUrl: "http://localhost:8000",
      accessToken: "jwt"
    });
    vi.spyOn(client, "listActivity").mockResolvedValue({
      items: [],
      total: 0,
      limit: 40,
      offset: 0
    });
    vi.spyOn(client, "listFamilyTravelActions").mockResolvedValue({
      items: [
        {
          id: "tr-1",
          action_type: "FIND_AUTO",
          status: "options_available",
          source_utterance: "Find an auto to ISKCON temple",
          pickup_location: null,
          destination: "ISKCON temple",
          provider: "unconfigured",
          vehicle_category: "auto",
          fare_source: "unavailable",
          estimated_fare: null,
          quoted_fare: null,
          currency: "INR",
          estimated_duration_minutes: null,
          distance_km: null,
          quote_expires_at: null,
          provider_booking_id: null,
          confirmation_timestamp: null,
          booking_timestamp: null,
          error_code: null,
          error_message: null,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString()
        }
      ],
      total: 1,
      limit: 30,
      offset: 0
    });

    render(<ActivityPage client={client} onOpenConversation={() => {}} />);

    await waitFor(() => {
      expect(screen.getByText(/Travel Requests/i)).toBeInTheDocument();
      expect(screen.getAllByText(/ISKCON temple/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText(/options available/i)).toBeInTheDocument();
      expect(screen.getByText(/Fare: Unavailable/i)).toBeInTheDocument();
    });
  });
});
