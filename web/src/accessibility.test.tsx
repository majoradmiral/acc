import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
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
  if (url.endsWith("/management/queues")) return { queues: [], unassigned: [] };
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
  window.history.replaceState({}, "", "/staff/workbench");
  window.sessionStorage.clear();
  window.sessionStorage.setItem("acc_demo_access_token", "test-demo-token");
  window.sessionStorage.setItem("acc_demo_role", "INVESTIGATOR");
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/auth/demo")) {
      const body = JSON.parse(String(init?.body ?? "{}"));
      return response({
        access_token: "test-demo-token",
        token_type: "bearer",
        expires_in: 28800,
        actor: { subject: `demo:${body.role.toLowerCase()}`, role: body.role },
        simulation_only: true,
      });
    }
    return response(payloadFor(url));
  }));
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
  window.sessionStorage.clear();
  vi.unstubAllGlobals();
});

async function renderView(buttonName?: string, headingName = "Case workbench") {
  const result = render(<App />);
  await waitFor(() => {
    expect(screen.getByRole("heading", { level: 1, name: "Case workbench" })).toBeTruthy();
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
  it("provides a public landing page at the root", async () => {
    window.history.replaceState({}, "", "/");
    const { container } = render(<App />);

    expect(screen.getByRole("heading", {
      name: "A clearer way to prepare a complaint about an advocate.",
    })).toBeTruthy();
    expect(screen.getByRole("link", { name: /staff demo sign-in/i })).toBeTruthy();
    expect(await axe(container)).toHaveNoViolations();
  }, 30000);

  it("keeps staff queues in the separate staff navigation shell", async () => {
    window.history.replaceState({}, "", "/staff/queues");
    window.sessionStorage.setItem("acc_demo_role", "SUPERADMIN");
    const { container } = render(<App />);

    expect(await screen.findByRole("heading", { name: "Division queues" })).toBeTruthy();
    expect(screen.getByRole("navigation", { name: "Staff navigation" })).toBeTruthy();
    expect(screen.queryByRole("navigation", { name: "Main navigation" })).toBeNull();
    expect(await axe(container)).toHaveNoViolations();
  }, 30000);

  it("exposes applicant navigation on narrow screens", async () => {
    window.history.replaceState({}, "", "/dashboard");
    render(<App />);

    fireEvent.click(screen.getByRole("button", { name: "Menu" }));

    const mobileNav = screen.getByRole("navigation", { name: "Mobile navigation" });
    expect(within(mobileNav).getByRole("link", { name: "My Complaints" })).toBeTruthy();
  });

  it("clears the demo session when the applicant logs out", async () => {
    window.history.replaceState({}, "", "/dashboard");
    render(<App />);

    fireEvent.click(screen.getByRole("button", { name: /log out/i }));

    await waitFor(() => expect(window.location.pathname).toBe("/sign-in"));
    expect(window.sessionStorage.getItem("acc_demo_access_token")).toBeNull();
    expect(window.sessionStorage.getItem("acc_demo_role")).toBeNull();
  });

  it("takes the demo role switcher to the matching applicant surface", async () => {
    render(<App />);

    fireEvent.change(screen.getByLabelText(/demo role/i), {
      target: { value: "COMPLAINANT" },
    });

    await waitFor(
      () => expect(window.location.pathname).toBe("/dashboard"),
      { timeout: 5000 },
    );
    expect(
      await screen.findByRole(
        "heading",
        { name: "Your complaint journey" },
        { timeout: 5000 },
      ),
    ).toBeTruthy();
  });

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

    expect(screen.getByLabelText(/demo role/i)).toBeTruthy();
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

  it("shows the selected case in the sync drawer", async () => {
    await renderLoadedApp();

    fireEvent.click(screen.getByRole("button", { name: /sync drawer/i }));

    expect(await screen.findByText("Emitted events for case C-GOLDEN:")).toBeTruthy();
  });

  it("creates a simulation-only session for the selected demo role", async () => {
    window.history.replaceState({}, "", "/sign-in");
    render(<App />);

    fireEvent.change(screen.getByLabelText(/choose a simulated role/i), {
      target: { value: "COMPLAINANT" },
    });
    fireEvent.click(screen.getByRole("button", { name: /continue as this demo role/i }));

    await waitFor(() => expect(window.location.pathname).toBe("/dashboard"));
    expect(window.sessionStorage.getItem("acc_demo_access_token")).toBe("test-demo-token");
    expect(window.sessionStorage.getItem("acc_demo_role")).toBe("COMPLAINANT");
  });

  it("routes staff demo identities into the staff shell", async () => {
    window.history.replaceState({}, "", "/sign-in");
    render(<App />);

    fireEvent.change(screen.getByLabelText(/choose a simulated role/i), {
      target: { value: "SUPERADMIN" },
    });
    fireEvent.click(screen.getByRole("button", { name: /continue as this demo role/i }));

    await waitFor(() => expect(window.location.pathname).toBe("/staff/workbench"));
    expect(await screen.findByRole("heading", { name: "Case workbench" })).toBeTruthy();
    expect(screen.getByRole("navigation", { name: "Staff navigation" })).toBeTruthy();
  });
});
