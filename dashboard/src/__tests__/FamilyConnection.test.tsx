import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { SakhieWebClient } from "../services/apiClient";
import { AuthPage } from "../pages/AuthPage";
import { FamilyConnectionPage } from "../pages/FamilyConnectionPage";

describe("Stage 7 web auth and Family Connection page", () => {
  it("renders son sign in and create account toggle", () => {
    render(
      <AuthPage baseUrl="http://localhost:8000" onAuthenticated={() => {}} />
    );
    expect(screen.getByText("Sakhie Family Portal")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Create account" })).toBeInTheDocument();
  });

  it("shows read-only consent permissions for connected mother", async () => {
    const client = new SakhieWebClient({
      baseUrl: "http://localhost:8000",
      accessToken: "fake-jwt"
    });
    vi.spyOn(client, "listPairedRelationships").mockResolvedValue([
      {
        id: "rel-1",
        elderly_user_id: "m1",
        elderly_name: "Lakshmi Amma",
        caregiver_user_id: "s1",
        caregiver_name: "Arvind",
        relationship_label: "son",
        status: "accepted",
        accepted_at: new Date().toISOString(),
        revoked_at: null,
        consents: {
          relationship_id: "rel-1",
          relationship_status: "accepted",
          share_conversation_transcripts: false,
          share_activity_history: true,
          share_voice_message_status: true,
          share_payment_requests: false,
          granted_at: new Date().toISOString(),
          updated_at: new Date().toISOString()
        }
      }
    ]);
    vi.spyOn(client, "listInvitations").mockResolvedValue([]);

    render(
      <FamilyConnectionPage
        client={client}
        isAuthenticated={true}
        onRequireSignIn={() => {}}
      />
    );

    await waitFor(() => {
      expect(screen.getByText("Lakshmi Amma")).toBeInTheDocument();
      expect(screen.getByText(/read-only/i)).toBeInTheDocument();
      expect(screen.getByText(/Generate QR Invitation/i)).toBeInTheDocument();
    });
  });

  it("shows revoked state cleanly when mother disconnects", async () => {
    const client = new SakhieWebClient({
      baseUrl: "http://localhost:8000",
      accessToken: "fake-jwt"
    });
    vi.spyOn(client, "listPairedRelationships").mockResolvedValue([
      {
        id: "rel-1",
        elderly_user_id: "m1",
        elderly_name: "Lakshmi Amma",
        caregiver_user_id: "s1",
        caregiver_name: "Arvind",
        relationship_label: "son",
        status: "revoked",
        accepted_at: new Date().toISOString(),
        revoked_at: new Date().toISOString(),
        consents: null
      }
    ]);
    vi.spyOn(client, "listInvitations").mockResolvedValue([]);

    render(
      <FamilyConnectionPage
        client={client}
        isAuthenticated={true}
        onRequireSignIn={() => {}}
      />
    );

    await waitFor(() => {
      expect(screen.getByText(/no longer have access/i)).toBeInTheDocument();
    });
  });
});
