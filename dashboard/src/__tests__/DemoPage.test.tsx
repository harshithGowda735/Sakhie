import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DemoPage } from "../pages/DemoPage";

describe("Interactive DemoPage", () => {
  it("labels demo mode, navigates steps, completes demo reminder without network calls, and resets", () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    render(<DemoPage onExitDemo={() => {}} />);

    expect(screen.getByText(/DEMO MODE/i)).toBeInTheDocument();
    expect(screen.getByText(/Step 1 of 6/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Next/i }));
    expect(screen.getByText(/Step 2 of 6/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Next/i }));
    expect(screen.getByText(/Step 3 of 6/i)).toBeInTheDocument();
    expect(screen.getByText("Scheduled")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Mark reminder completed/i }));
    expect(screen.getByText(/Completed in Demo/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Reset Demo/i }));
    expect(screen.getByText(/Step 1 of 6/i)).toBeInTheDocument();

    expect(fetchSpy).not.toHaveBeenCalled();
    fetchSpy.mockRestore();
  });
});
