import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { axe, toHaveNoViolations } from "jest-axe";
import { App } from "./main";

expect.extend(toHaveNoViolations);

const caseSummary = {
  id: "C-GOLDEN",
  state: "SUBMITTED",
  flags: [],
  audit: [],
  deadlines: {},
};

const ledger = {
  received: "4500000",
  accounted: "1200000",
  unaccounted_gap: "3300000",
  complete: true,
  needs_human_review: false,
  status: "UNACCOUNTED_FUNDS",
  pending_review: [],
};

const complaint = {
  case_id: "C-GOLDEN",
  complainant: { name: "Test Complainant", email: "c@example.com", phone: "0700000000" },
  respondent: { advocate: "Advocate One", firm: "Firm One" },
  grounds: ["MISAPPROPRIATION_OR_NON_ACCOUNTING_OF_CLIENT_FUNDS"],
  summary: "Client funds were not remitted after a written demand.",
  remedy_requested: "Refund of client funds",
  requested_amount: "3300000",
  submitted_at: "2026-01-10T09:00:00Z",
  required_documents: ["Fee agreement", "Bank statements"],
  documents_on_file: [],
};

const grounds = [
  {
    code: "MISAPPROPRIATION_OR_NON_ACCOUNTING_OF_CLIENT_FUNDS",
    title: "Client funds or property not accounted for",
    description: "Client money is missing, mixed, or not remitted on request.",
    required_documents: ["Fee agreement", "Bank statements"],
  },
];

const contact = {
  department: "Advocates Complaints Commission",
  legal_basis: "Advocates Act",
  physical_address: "Nairobi",
  postal_address: "PO Box 1",
  telephone: ["020 0000000"],
  email: "complaints@example.invalid",
  portal: "https://example.invalid",
};

function response(data: unknown) {
  return { ok: true, json: async () => data } as Response;
}

function payloadFor(url: string): unknown {
  if (url.endsWith("/cases")) return [caseSummary];
  if (/\/cases\/[^/]+\/ledger$/.test(url)) return ledger;
  if (/\/complaints\/[^/]+\/details$/.test(url)) return complaint;
  if (/\/cases\/[^/]+\/orders$/.test(url)) return [];
  if (/\/cases\/[^/]+$/.test(url)) return caseSummary;
  if (url.endsWith("/events")) return [];
  if (url.endsWith("/grounds")) return grounds;
  if (url.endsWith("/reference/orders")) return [];
  if (url.endsWith("/reference/contact")) return contact;
  if (url.endsWith("/certificates")) return [];
  return [];
}

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => response(payloadFor(String(input)))));
  vi.stubGlobal("matchMedia", vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })));
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function renderView(buttonName?: string, headingName = "C-GOLDEN") {
  const result = render(<App />);
  await waitFor(() => {
    expect(screen.getByRole("heading", { level: 1, name: "C-GOLDEN" })).toBeTruthy();
  });
  if (buttonName) {
    fireEvent.click(screen.getByRole("button", { name: buttonName }));
    await waitFor(() => {
      expect(screen.getByRole("heading", { level: 1, name: headingName })).toBeTruthy();
    });
  }
  return result;
}

const renderLoadedApp = () => renderView();

describe("accessibility checks", () => {
  it("has no axe violations on the workbench view", async () => {
    const { container } = await renderLoadedApp();
    expect(await axe(container)).toHaveNoViolations();
  }, 30000);

  it("has no axe violations on the file complaint view", async () => {
    const { container } = await renderView("File complaint", "File a complaint");
    expect(await axe(container)).toHaveNoViolations();
  }, 30000);

  it("has no axe violations on the grounds guidance view", async () => {
    const { container } = await renderView(
      "Grounds & documents",
      "Grounds of misconduct and required documents",
    );
    expect(await axe(container)).toHaveNoViolations();
  }, 30000);

  it("has no axe violations on the good standing view", async () => {
    const { container } = await renderView("Good standing", "Certificates of good standing");
    expect(await axe(container)).toHaveNoViolations();
  }, 30000);

  it("links the skip link to the main landmark and labels key controls", async () => {
    await renderLoadedApp();

    const skip = screen.getByRole("link", { name: /skip to main content/i });
    expect(skip.getAttribute("href")).toBe("#main");
    expect(document.getElementById("main")?.tagName).toBe("MAIN");

    expect(screen.getByLabelText(/view as/i)).toBeTruthy();
    expect(screen.getByLabelText(/add another document/i)).toBeTruthy();
  });

  it("traps focus in the sync drawer and restores focus when it closes", async () => {
    await renderLoadedApp();

    const trigger = screen.getByRole("button", { name: /sync drawer/i });
    trigger.focus();
    fireEvent.click(trigger);

    const dialog = await screen.findByRole("dialog", { name: /mock agency sync/i });
    const close = screen.getByRole("button", { name: /close sync drawer/i });
    expect(document.activeElement).toBe(close);

    fireEvent.keyDown(close, { key: "Tab" });
    await waitFor(() => expect(dialog.contains(document.activeElement)).toBe(true));

    fireEvent.keyDown(document.activeElement ?? close, { key: "Escape" });
    await waitFor(() => expect(document.activeElement).toBe(trigger));
  });
});
