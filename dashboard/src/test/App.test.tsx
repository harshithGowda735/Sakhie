import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";

describe("App landing page and dashboard navigation", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders dark Sakhie landing page and navigates through the light dashboard", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          status: "ok",
          app_name: "Sakhie Backend",
          environment: "development",
          mock_mode: false,
          database: "connected"
        })
      })
    );

    render(<App />);
    // Landing page renders with Sakhie branding & Sarvam section
    expect(screen.getAllByText("Sakhie").length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Built with Sarvam/i)).toBeInTheDocument();
    expect(screen.getByText(/They have stories\. Who is listening\?/i)).toBeInTheDocument();

    // Open light dashboard portal
    fireEvent.click(screen.getByRole("button", { name: /Open portal/i }));
    expect(screen.getByText(/Stay connected with Amma/i)).toBeInTheDocument();
    expect(await screen.findByText(/Not linked/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Record" }));
    expect(screen.getByText("Record a Voice Message")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Voice Notes" }));
    expect(screen.getByText("Sent Voice Messages")).toBeInTheDocument();

    fireEvent.click(screen.getAllByRole("button", { name: "Settings" })[0]);
    expect(screen.getByText("Communication Settings")).toBeInTheDocument();
    expect(screen.getByText(/Not production authentication/i)).toBeInTheDocument();
  });
});
