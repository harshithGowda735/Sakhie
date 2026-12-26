import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { PhonePreview } from "../components/PhonePreview";

describe("PhonePreview component", () => {
  it("renders saved names, switches states, and updates language", () => {
    render(
      <PhonePreview
        elderName="Lakshmi"
        familyName="Arvind"
        hasVoiceNote={true}
        defaultState="idle"
        defaultLanguage="hi-IN"
      />
    );

    expect(screen.getByText("What Lakshmi sees")).toBeInTheDocument();
    expect(screen.getByText("Namaste, Lakshmi")).toBeInTheDocument();
    expect(screen.getByText("Button dabaiye aur boliye")).toBeInTheDocument();
    expect(screen.getByText("Arvind ko call karein")).toBeInTheDocument();
    expect(screen.getByText("Arvind ka voice note")).toBeInTheDocument();

    // Switch to Listening state
    fireEvent.click(screen.getByRole("button", { name: "Listening" }));
    expect(screen.getByText("Sun rahi hoon…")).toBeInTheDocument();

    // Switch to Speaking state -> honest AI badge visible
    fireEvent.click(screen.getByRole("button", { name: "Speaking" }));
    expect(screen.getByText("AI awaaz · Sakhie")).toBeInTheDocument();

    // Switch to Reminder state
    fireEvent.click(screen.getByRole("button", { name: "Reminder" }));
    expect(screen.getByText("Haan, le li")).toBeInTheDocument();

    // Switch to Story offer state
    fireEvent.click(screen.getByRole("button", { name: "Story offer" }));
    expect(screen.getByText("Ye ending Arvind ke liye bachayein?")).toBeInTheDocument();

    // Cycle language chip: Hindi -> Kannada
    fireEvent.click(screen.getByRole("button", { name: "हिंदी" }));
    expect(screen.getByRole("button", { name: "ಕನ್ನಡ" })).toBeInTheDocument();
    expect(screen.getByText(/Arvind ಅವರಿಗೆ ಉಳಿಸೋಣವಾ/i)).toBeInTheDocument();
  });

  it("hides voice note card when hasVoiceNote is false", () => {
    render(
      <PhonePreview elderName="Lakshmi" familyName="Arvind" hasVoiceNote={false} />
    );
    expect(screen.queryByText(/voice note/i)).not.toBeInTheDocument();
  });
});
