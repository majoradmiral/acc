const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";
export const DEMO_TOKEN_KEY = "acc_demo_access_token";
export const DEMO_ROLE_KEY = "acc_demo_role";

export interface DemoSession {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
  actor: { subject: string; role: string };
  simulation_only: true;
}

export interface RegistryIntakeResult {
  id: string;
  state: string;
  channel: string;
  received_at: string;
  form_language: string;
  form_signed: boolean;
  filed_on_behalf: boolean;
  authorization_received: boolean | null;
  documents_received: string[];
  file_reference_number: string;
  tracking_number: string;
  physical_docket_location: string | null;
  received_by: string;
  receipt_status: "READY_FOR_REVIEW" | "ACTION_REQUIRED";
  completion_gaps: string[];
  audit_seq: number;
  outbox_id: number;
}

export interface HelpFormName {
  surname: string | null;
  first_name: string | null;
  other_names: string | null;
  title?: string | null;
  identification_type?: string | null;
  identification_number?: string | null;
}

export interface HelpFormAddress {
  postal_address?: string | null;
  postcode?: string | null;
  town?: string | null;
  building?: string | null;
  street?: string | null;
  county?: string | null;
  sub_county?: string | null;
  division?: string | null;
  location?: string | null;
  sub_location?: string | null;
}

export interface HelpFormContacts {
  mobile?: string | null;
  office?: string | null;
  home?: string | null;
  email?: string | null;
}

export interface RegistryHelpForm {
  schema_version: 1;
  filer: {
    name: HelpFormName;
    postal_address: string | null;
    physical_address: HelpFormAddress;
    contacts: HelpFormContacts;
  };
  represented_person: {
    full_name: string | null;
    postal_address: string | null;
    reason: string | null;
    authorized_to_act: boolean | null;
  };
  respondent_advocate: {
    name: HelpFormName;
    firm_name: string | null;
    firm_size: string | null;
    postal_address: string | null;
    postcode: string | null;
    town: string | null;
    physical_address: HelpFormAddress;
    contacts: HelpFormContacts;
  };
  relationship_to_advocate: string | null;
  other_relationship: string | null;
  client_matter: {
    first_contact_date: string | null;
    last_contact_date: string | null;
    complaint_raised_in_writing: boolean | null;
    raised_with: string | null;
    correspondence_enclosed: boolean | null;
    why_not_raised_in_writing: string | null;
    advocate_file_reference: string | null;
    first_raised_date: string | null;
    advocate_stopped_acting: boolean | null;
    last_contact_details: string | null;
    fee_note_received: boolean | null;
    written_fee_agreement: boolean | null;
    no_written_fee_agreement_understanding: string | null;
    fees_paid: boolean | null;
    amount_paid: string | null;
    receipts_issued: boolean | null;
    taken_to_court_for_fees: string | null;
    fee_proceedings_date: string | null;
  };
  new_advocate: {
    instructed: boolean | null;
    name: HelpFormName;
    firm_name: string | null;
    postal_address: string | null;
    postcode: string | null;
    physical_address: HelpFormAddress;
    contacts: HelpFormContacts;
    date_instructed: string | null;
    may_contact: boolean | null;
  };
  work_details: {
    work_description: string | null;
    status: string | null;
    suit_filed: boolean | null;
    suit_number: string | null;
    court: string | null;
    parties: string | null;
    stage: string | null;
    court_documents: string[];
  };
  estate_details: {
    estate_matter: boolean | null;
    deceased_name: string | null;
    date_of_death: string | null;
    administrators: string | null;
    is_beneficiary: boolean | null;
    other_beneficiaries: string | null;
  };
  road_accident_details: {
    road_accident_matter: boolean | null;
    persons_injured_or_killed: string | null;
    insured_or_defendant: string | null;
    insurer: string | null;
    policy_number: string | null;
    claim_number: string | null;
    settlement_amount: string | null;
    amount_paid_to_beneficiary: string | null;
  };
  complaint_description: string | null;
  requested_remedies: string[];
  documents_requested_back: string[];
  other_remedy_details: string | null;
  declaration_date: string | null;
}

async function request(
  input: RequestInfo | URL,
  init?: RequestInit,
): Promise<Response> {
  const token = typeof window === "undefined"
    ? null
    : window.sessionStorage.getItem(DEMO_TOKEN_KEY);
  const response = await fetch(`${API}${String(input).startsWith("http") ? "" : ""}${input}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });
  if (response.status === 401 && token && typeof window !== "undefined") {
    window.sessionStorage.removeItem(DEMO_TOKEN_KEY);
    window.sessionStorage.removeItem(DEMO_ROLE_KEY);
    throw new Error("Demo session expired. Please sign in again.");
  }
  return response;
}

async function asJson<T>(response: Response): Promise<T | null> {
  if (!response.ok) return null;
  return (await response.json()) as T;
}

export interface CaseSummary {
  id: string;
  state: string;
  respondent_advocate?: string;
  respondent_firm?: string;
  grounds?: string[];
}

export interface CaseDetail {
  id: string;
  state: string;
  flags: string[];
  audit: Array<Record<string, unknown>>;
  deadlines: Record<string, string>;
}

export interface Ledger {
  received: string;
  accounted: string;
  unaccounted_gap: string;
  complete: boolean;
  needs_human_review: boolean;
  status: string;
  pending_review: Array<{ source_evidence_id: string; amount: string }>;
}

export interface EvidenceItem {
  id: string;
  case_id: string;
  filename: string;
  sha256: string;
  size: number;
  uploaded_at: string;
  uploaded_by: string;
}

export interface SyncEvent {
  id: number;
  case_id: string;
  adapter: string;
  event_type: string;
  payload: unknown;
  created_at: string;
}

export type Division =
  | "REGISTRY"
  | "INVESTIGATOR"
  | "ADR_OFFICER"
  | "PROSECUTOR"
  | "TRIBUNAL"
  | "ENFORCEMENT";

export interface QueueCase {
  case_id: string;
  state: string;
  officer: string | null;
  assigned_at: string | null;
  overdue: boolean;
  overdue_deadlines: string[];
  can_request_handoff: boolean;
}

export interface PendingHandoff {
  id: number;
  case_id: string;
  from_division: Division;
  to_division: Division;
  reason: string;
  requested_by: string;
  requested_at: string;
  can_decide: boolean;
}

export interface DivisionQueue {
  division: Division;
  cases: QueueCase[];
  case_count: number;
  overdue_count: number;
  pending_handoffs: PendingHandoff[];
  pending_handoff_count: number;
}

export interface ManagementQueues {
  queues: DivisionQueue[];
  unassigned: QueueCase[];
}

async function checkedJson<T>(response: Response, failureMessage: string): Promise<T> {
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(error?.detail || failureMessage);
  }
  return (await response.json()) as T;
}

export async function fetchCases(): Promise<CaseSummary[]> {
  const response = await request("/cases");
  return (await asJson<CaseSummary[]>(response)) ?? [];
}

export async function fetchCase(caseId: string): Promise<CaseDetail> {
  const response = await request(`/cases/${caseId}`);
  return (await asJson<CaseDetail>(response)) ?? ({} as CaseDetail);
}

export async function fetchLedger(caseId: string): Promise<Ledger> {
  const response = await request(`/cases/${caseId}/ledger`);
  return (await asJson<Ledger>(response)) ?? ({} as Ledger);
}

export async function fetchEvidence(caseId: string): Promise<EvidenceItem[]> {
  const response = await request(`/cases/${caseId}/evidence`);
  return (await asJson<EvidenceItem[]>(response)) ?? [];
}

export async function verifyEvidence(caseId: string, evidenceId: string): Promise<unknown> {
  const response = await request(`/cases/${caseId}/evidence/${evidenceId}/verify`, {
    method: "POST",
  });
  return asJson(response);
}

export async function fetchEvents(): Promise<SyncEvent[]> {
  const response = await request("/events");
  return (await asJson<SyncEvent[]>(response)) ?? [];
}

export async function syncCase(
  caseId: string,
  adapter: string,
  eventType: string,
): Promise<unknown> {
  const response = await request(
    `/cases/${caseId}/sync?adapter=${encodeURIComponent(adapter)}&event_type=${encodeURIComponent(eventType)}`,
    { method: "POST" },
  );
  return asJson(response);
}

export async function fetchManagementQueues(): Promise<ManagementQueues> {
  return checkedJson(
    await request("/management/queues"),
    "Unable to load division queues",
  );
}

export async function requestCaseHandoff(
  caseId: string,
  toDivision: Division,
  reason: string,
): Promise<{ id: number; status: string }> {
  return checkedJson(
    await request(`/cases/${encodeURIComponent(caseId)}/handoffs`, {
      method: "POST",
      body: JSON.stringify({ to_division: toDivision, reason }),
    }),
    "Unable to request handoff",
  );
}

export async function acceptCaseHandoff(
  caseId: string,
  handoffId: number,
): Promise<{ status: string }> {
  return checkedJson(
    await request(
      `/cases/${encodeURIComponent(caseId)}/handoffs/${handoffId}/accept`,
      { method: "POST" },
    ),
    "Unable to accept handoff",
  );
}

export async function rejectCaseHandoff(
  caseId: string,
  handoffId: number,
  reason: string,
): Promise<{ status: string }> {
  return checkedJson(
    await request(
      `/cases/${encodeURIComponent(caseId)}/handoffs/${handoffId}/reject`,
      { method: "POST", body: JSON.stringify({ reason }) },
    ),
    "Unable to reject handoff",
  );
}

export async function createDemoSession(role: string): Promise<DemoSession> {
  const response = await request("/auth/demo", {
    method: "POST",
    body: JSON.stringify({ role }),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(error?.detail || "Unable to start a demo session");
  }
  return (await response.json()) as DemoSession;
}

export async function recordRegistryIntake(payload: {
  complaint: {
    complainant_name: string;
    complainant_email: string | null;
    complainant_phone: string | null;
    respondent_advocate: string;
    respondent_firm: string;
    grounds: string[];
    summary: string;
    remedy_requested: string;
    requested_amount: string | null;
  };
  help_form: RegistryHelpForm;
  receipt: {
    channel: "PHYSICAL" | "EMAIL" | "ONLINE";
    received_at: string;
    form_language: "ENGLISH" | "KISWAHILI";
    form_signed: boolean;
    filed_on_behalf: boolean;
    authorization_received: boolean | null;
    documents_received: string[];
    file_reference_number: string;
    tracking_number: string;
    physical_docket_location: string | null;
  };
}): Promise<RegistryIntakeResult> {
  const response = await request("/registry/intake", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(error?.detail || "Unable to record Registry intake");
  }
  return (await response.json()) as RegistryIntakeResult;
}

export { API, request, asJson };