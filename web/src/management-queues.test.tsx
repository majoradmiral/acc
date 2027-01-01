import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { axe, toHaveNoViolations } from "jest-axe";
import { ManagementQueues } from "@/pages/management-queues";

expect.extend(toHaveNoViolations);

afterEach(() => {
  cleanup();
  window.sessionStorage.clear();
  vi.unstubAllGlobals();
});

function jsonResponse(data: unknown, ok = true) {
  return { ok, json: async () => data } as Response;
}

function setRole(role: string) {
  window.sessionStorage.setItem("acc_demo_role", role);
  window.sessionStorage.setItem("acc_demo_access_token", "demo-token");
}

describe("division management queues", () => {
  it("summarizes queue workload and highlights unassigned cases for superadmin", async () => {
    setRole("SUPERADMIN");
    vi.stubGlobal("fetch", vi.fn(async () => jsonResponse({
      queues: [{
        division: "REGISTRY",
        cases: [{
          case_id: "ACC-20270101-ABC123",
          state: "SUBMITTED",
          officer: "demo:registry",
          assigned_at: "2027-01-01T10:00:00+00:00",
          overdue: true,
          overdue_deadlines: ["advocate_response"],
          can_request_handoff: false,
        }],
        case_count: 1,
        overdue_count: 1,
        pending_handoffs: [],
        pending_handoff_count: 0,
      }],
      unassigned: [{
        case_id: "ACC-20270101-XYZ789",
        state: "REGISTERED",
        officer: null,
        assigned_at: null,
        overdue: false,
        overdue_deadlines: [],
        can_request_handoff: false,
      }],
    })));

    render(<ManagementQueues />);

    expect(
      (await screen.findByRole("article", { name: "Cases in divisions" })).textContent,
    ).toContain("1");
    expect(screen.getByRole("article", { name: "Overdue" }).textContent).toContain("1");
    expect(screen.getByRole("article", { name: "Awaiting assignment" }).textContent).toContain("1");
    expect(screen.getByText("ACC-20270101-XYZ789")).toBeTruthy();
  });

  it("shows assigned cases and requests a handoff from the authenticated division", async () => {
    setRole("REGISTRY");
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/management/queues")) {
        return jsonResponse({
          queues: [{
            division: "REGISTRY",
            cases: [{
              case_id: "ACC-20270101-ABC123",
              state: "SUBMITTED",
              officer: "demo:registry",
              assigned_at: "2027-01-01T10:00:00+00:00",
              overdue: true,
              overdue_deadlines: ["advocate_response"],
              can_request_handoff: true,
            }],
            case_count: 1,
            overdue_count: 1,
            pending_handoffs: [],
            pending_handoff_count: 0,
          }],
          unassigned: [],
        });
      }
      if (url.endsWith("/cases/ACC-20270101-ABC123/handoffs")) {
        return jsonResponse({
          id: 8,
          status: "REQUESTED",
          to_division: "INVESTIGATOR",
        });
      }
      return jsonResponse({});
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<ManagementQueues />);
    expect(await screen.findByText("ACC-20270101-ABC123")).toBeTruthy();
    expect(screen.getByText(/overdue: advocate_response/i)).toBeTruthy();
    fireEvent.change(screen.getByLabelText(/receiving division/i), {
      target: { value: "INVESTIGATOR" },
    });
    fireEvent.change(screen.getByLabelText(/handoff reason/i), {
      target: { value: "Registry review is complete." },
    });
    fireEvent.click(screen.getByRole("button", { name: /request handoff/i }));

    expect((await screen.findByRole("status")).textContent).toMatch(/handoff requested/i);
    const requestCall = fetchMock.mock.calls.find(([input]) =>
      String(input).endsWith("/cases/ACC-20270101-ABC123/handoffs")
    );
    expect(requestCall).toBeTruthy();
    expect(JSON.parse(String(requestCall?.[1]?.body))).toEqual({
      to_division: "INVESTIGATOR",
      reason: "Registry review is complete.",
    });
  });

  it("lets only the receiving queue accept an incoming handoff", async () => {
    setRole("INVESTIGATOR");
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/management/queues")) {
        return jsonResponse({
          queues: [{
            division: "INVESTIGATOR",
            cases: [],
            case_count: 0,
            overdue_count: 0,
            pending_handoffs: [{
              id: 8,
              case_id: "ACC-20270101-ABC123",
              from_division: "REGISTRY",
              to_division: "INVESTIGATOR",
              requested_by: "demo:registry",
              requested_at: "2027-01-01T10:00:00+00:00",
              reason: "Registry review is complete.",
              can_decide: true,
            }],
            pending_handoff_count: 1,
          }],
          unassigned: [],
        });
      }
      if (url.endsWith("/8/accept")) {
        return jsonResponse({ status: "ACCEPTED" });
      }
      return jsonResponse({});
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<ManagementQueues />);
    expect(await screen.findByRole("heading", {
      name: /incoming handoff.*ACC-20270101-ABC123/i,
    })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /accept handoff/i }));

    expect((await screen.findByRole("status")).textContent).toMatch(/handoff accepted/i);
    expect(fetchMock.mock.calls.some(([input]) =>
      String(input).endsWith("/cases/ACC-20270101-ABC123/handoffs/8/accept")
    )).toBe(true);
  });

  it("has no accessibility violations", async () => {
    setRole("SUPERADMIN");
    vi.stubGlobal("fetch", vi.fn(async () => jsonResponse({
      queues: [{
        division: "REGISTRY",
        cases: [],
        case_count: 0,
        overdue_count: 0,
        pending_handoffs: [],
        pending_handoff_count: 0,
      }],
      unassigned: [],
    })));
    const { container } = render(<ManagementQueues />);

    expect(await axe(container)).toHaveNoViolations();
  });
});
