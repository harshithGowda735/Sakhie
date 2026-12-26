import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";

describe("App navigation and dashboard", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders warm greeting, empty state when unlinked, and navigates across pages", async () => {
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
    expect(screen.getByText(/Stay connected with Amma/i)).toBeInTheDocument();
    expect(await screen.findByText(/Not linked/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Record" }));
    expect(screen.getByText("Record a Voice Message")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Messages" }));
    expect(screen.getByText("Sent Voice Messages")).toBeInTheDocument();

    fireEvent.click(screen.getAllByRole("button", { name: "Settings" })[0]);
    expect(screen.getByText("Communication Settings")).toBeInTheDocument();
    expect(screen.getByText(/Not production authentication/i)).toBeInTheDocument();
  });
});
