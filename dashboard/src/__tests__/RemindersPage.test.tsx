import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { SakhieWebClient } from "../services/apiClient";
import { RemindersPage } from "../pages/RemindersPage";

describe("Son-managed RemindersPage", () => {
  it("renders reminder creation form and real delivery status", async () => {
    const client = new SakhieWebClient({ baseUrl: "http://localhost:8000", accessToken: "jwt" });
    vi.spyOn(client, "listFamilyReminders").mockResolvedValue([
      {
        id: "rem-1",
        relationship_id: "rel-1",
        title: "Breakfast",
        category: "meal",
        spoken_message: "Amma, it's time to have your breakfast.",
        schedule_type: "daily",
        scheduled_local_time: "08:30",
        timezone: "Asia/Kolkata",
        recurrence_days: null,
        start_date: "2026-12-26",
        end_date: null,
        status: "active",
        version: 1,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        upcoming_occurrences: [
          {
            id: "occ-1",
            reminder_id: "rem-1",
            reminder_version: 1,
            scheduled_at_utc: new Date().toISOString(),
            local_timezone: "Asia/Kolkata",
            spoken_message_snapshot: "Amma, it's time to have your breakfast.",
            status: "speech_completed",
            synced_at: null,
            notification_displayed_at: null,
            speech_started_at: null,
            speech_completed_at: null,
            acknowledged_at: null,
            error_message: null
          }
        ]
      }
    ]);

    render(
      <RemindersPage
        client={client}
        relationship={{
          id: "rel-1",
          elderly_user_id: "m1",
          elderly_name: "Lakshmi",
          caregiver_user_id: "s1",
          caregiver_name: "Arvind",
          relationship_label: "son",
          is_primary_contact: true
        }}
      />
    );

    expect(screen.getByText("Create reminder")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("Breakfast")).toBeInTheDocument();
      expect(screen.getByText(/speech completed/i)).toBeInTheDocument();
    });
  });
});
