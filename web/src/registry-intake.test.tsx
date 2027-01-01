import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { axe, toHaveNoViolations } from "jest-axe";
import { StaffDashboard } from "@/pages/staff-dashboard";

expect.extend(toHaveNoViolations);

afterEach(() => {
  cleanup();
  window.sessionStorage.clear();
  vi.unstubAllGlobals();
});

function fillRequiredFields() {
  fireEvent.change(screen.getByLabelText(/date and time received/i), {
    target: { value: "2027-01-01T10:00" },
  });
  fireEvent.change(screen.getByLabelText(/file reference number/i), {
    target: { value: "ACC/REG/001/2027" },
  });
  fireEvent.change(screen.getByLabelText(/tracking number/i), {
    target: { value: "ACC/TRK/001/2027" },
  });
  fireEvent.change(screen.getByLabelText(/your surname/i), {
    target: { value: "Client" },
  });
  fireEvent.change(screen.getByLabelText(/your first name/i), {
    target: { value: "Jane" },
  });
  fireEvent.change(screen.getByLabelText(/^Advocate's surname$/i), {
    target: { value: "Omondi" },
  });
  fireEvent.change(screen.getByLabelText(/^Advocate's first name$/i), {
    target: { value: "Peter" },
  });
  fireEvent.change(screen.getByLabelText(/what are you dissatisfied with/i), {
    target: { value: "The advocate received funds but has not accounted for them." },
  });
}

describe("Registry intake", () => {
  it("records receipt metadata and reports the created case", async () => {
    window.sessionStorage.setItem("acc_demo_role", "REGISTRY");
    window.sessionStorage.setItem("acc_demo_access_token", "registry-token");
    const result = {
      id: "ACC-20270101-ABC123",
      state: "SUBMITTED",
      channel: "PHYSICAL",
      received_at: "2027-01-01T07:00:00+00:00",
      form_language: "ENGLISH",
      form_signed: true,
      filed_on_behalf: false,
      authorization_received: null,
      documents_received: ["signed_help_form"],
      file_reference_number: "ACC/REG/001/2027",
      tracking_number: "ACC/TRK/001/2027",
      physical_docket_location: "Registry shelf A-03",
      received_by: "demo:registry",
      receipt_status: "READY_FOR_REVIEW",
      completion_gaps: [],
      audit_seq: 1,
      outbox_id: 1,
    };
    const fetchMock = vi.fn(async () => ({
      ok: true,
      json: async () => result,
    }));
    vi.stubGlobal("fetch", fetchMock);

    render(<StaffDashboard />);
    fillRequiredFields();
    fireEvent.click(screen.getByLabelText(/signed help form received/i));
    fireEvent.click(screen.getByLabelText(/id\/passport\/licence copy/i));
    fireEvent.click(screen.getByLabelText(/m-pesa\/bank statement copy/i));
    fireEvent.change(screen.getByLabelText(/other supporting copy\/copies/i), {
      target: { value: "Insurance letter copy" },
    });
    fireEvent.click(screen.getByLabelText(/have my documents\/file returned/i));
    fireEvent.click(screen.getByRole("button", { name: /record registry receipt/i }));

    expect(await screen.findByText("ACC-20270101-ABC123")).toBeTruthy();
    expect(screen.getByText("ACC/REG/001/2027")).toBeTruthy();
    const [, request] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    const body = JSON.parse(String(request.body));
    expect(body.receipt).toMatchObject({
      channel: "PHYSICAL",
      form_signed: true,
      file_reference_number: "ACC/REG/001/2027",
      tracking_number: "ACC/TRK/001/2027",
      documents_received: [
        "identity_copy",
        "mpesa_or_bank_statement_copy",
        "Insurance letter copy",
      ],
    });
    expect(body.complaint).toMatchObject({
      complainant_name: "Jane Client",
      respondent_advocate: "Peter Omondi",
      grounds: [],
      remedy_requested: "Have my documents/file returned",
    });
    expect(body.help_form).toMatchObject({
      schema_version: 1,
      filer: { name: { first_name: "Jane", surname: "Client" } },
      requested_remedies: ["RETURN_FILE"],
    });
  }, 30000);

  it("shows follow-up gaps when the receipt needs action", async () => {
    window.sessionStorage.setItem("acc_demo_role", "REGISTRY");
    const actionRequired = {
      id: "ACC-20270101-ABC123",
      state: "SUBMITTED",
      channel: "PHYSICAL",
      received_at: "2027-01-01T07:00:00+00:00",
      form_language: "ENGLISH",
      form_signed: false,
      filed_on_behalf: false,
      authorization_received: null,
      documents_received: [],
      file_reference_number: "ACC/REG/001/2027",
      tracking_number: "ACC/TRK/001/2027",
      physical_docket_location: null,
      received_by: "demo:registry",
      receipt_status: "ACTION_REQUIRED",
      completion_gaps: ["signed_help_form"],
      audit_seq: 1,
      outbox_id: 1,
    };
    vi.stubGlobal("fetch", vi.fn(async () => ({
      ok: true,
      json: async () => actionRequired,
    })));

    render(<StaffDashboard />);
    fillRequiredFields();
    fireEvent.click(screen.getByLabelText(/have my documents\/file returned/i));
    fireEvent.click(screen.getByRole("button", { name: /record registry receipt/i }));

    expect(await screen.findByText("Follow-up needed: signed_help_form")).toBeTruthy();
  }, 30000);

  it("shows API errors instead of reporting a receipt", async () => {
    window.sessionStorage.setItem("acc_demo_role", "REGISTRY");
    vi.stubGlobal("fetch", vi.fn(async () => ({
      ok: false,
      status: 403,
      json: async () => ({ detail: "Registry role required" }),
    })));

    render(<StaffDashboard />);
    fillRequiredFields();
    fireEvent.click(screen.getByLabelText(/have my documents\/file returned/i));
    fireEvent.click(screen.getByRole("button", { name: /record registry receipt/i }));

    expect(await screen.findByRole("alert")).toBeTruthy();
    expect(screen.getByRole("alert").textContent).toBe("Registry role required");
    expect(screen.queryByText("Receipt recorded")).toBeNull();
  }, 30000);

  it("requires a requested outcome before sending intake data", () => {
    window.sessionStorage.setItem("acc_demo_role", "REGISTRY");
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    render(<StaffDashboard />);
    fillRequiredFields();
    fireEvent.click(screen.getByRole("button", { name: /record registry receipt/i }));

    expect(screen.getByRole("alert").textContent).toMatch(/select at least one requested outcome/i);
    expect(fetchMock).not.toHaveBeenCalled();
  }, 15000);

  it("does not show the Registry form for another demo role", () => {
    window.sessionStorage.setItem("acc_demo_role", "INVESTIGATOR");

    render(<StaffDashboard />);

    expect(screen.getByRole("alert").textContent).toMatch(/select the registry demo identity/i);
    expect(screen.queryByRole("button", { name: /record registry receipt/i })).toBeNull();
  });

  it("has no accessibility violations in the intake form", async () => {
    window.sessionStorage.setItem("acc_demo_role", "REGISTRY");
    const { container } = render(<StaffDashboard />);

    expect(await axe(container)).toHaveNoViolations();
  }, 30000);
});
