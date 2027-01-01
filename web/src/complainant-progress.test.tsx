import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { ComplaintDetail } from "@/pages/complaint-detail";
import { Dashboard } from "@/pages/dashboard";
import { Notices } from "@/pages/notices";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderPage(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/notices" element={<Notices />} />
        <Route path="/complaints/:caseId" element={<ComplaintDetail />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("complainant progress demo", () => {
  it("shows sample milestones and notice dates without requesting case records", () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    renderPage("/dashboard");

    expect(screen.getByRole("note", { name: "Demo data notice" })).toBeTruthy();
    expect(screen.getByText("DEMO-001")).toBeTruthy();
    expect(screen.getByText("Sample response deadline")).toBeTruthy();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("does not imply a notice exists for a sample case without one", () => {
    renderPage("/complaints/DEMO-003");

    expect(screen.getByText("No notice is recorded for this sample case.")).toBeTruthy();
    expect(screen.getByText(/synthetic examples/i)).toBeTruthy();
  });

  it("lists only samples with notices and omits response content", () => {
    renderPage("/notices");

    expect(screen.getByText("Sample case DEMO-001")).toBeTruthy();
    expect(screen.getByText("Sample case DEMO-002")).toBeTruthy();
    expect(screen.queryByText("Sample case DEMO-003")).toBeNull();
    expect(screen.queryByText(/advocate reply summary/i)).toBeNull();
  });
});
