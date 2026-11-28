import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

type View = "workbench" | "file" | "guidance" | "standing";

type CaseSummary = { id: string; state: string; flags: string[]; audit: unknown[] };
type CaseListItem = {
  id: string;
  state: string;
  respondent_advocate: string | null;
  respondent_firm: string | null;
  grounds: string[];
};
type Ledger = {
  received: string;
  accounted: string;
  unaccounted_gap: string;
  complete: boolean;
  needs_human_review: boolean;
  status: string;
  pending_review: { source_evidence_id: string; amount: string }[];
};
type SyncEvent = { id: number; adapter: string; event_type: string; created_at: string };
type ComplaintDetails = {
  case_id: string;
  complainant: { name: string; email: string; phone: string };
  respondent: { advocate: string; firm: string };
  grounds: string[];
  summary: string;
  remedy_requested: string;
  requested_amount: string | null;
  submitted_at: string;
  required_documents: string[];
  documents_on_file: { id: string; filename: string; uploaded_at: string }[];
};
type AccOrder = {
  id: number;
  case_id: string;
  order_type: string;
  rationale: string;
  issued_by: string;
  amount: string | null;
  issued_at: string;
};
type GroundInfo = {
  code: string;
  title: string;
  description: string;
  required_documents: string[];
};
type OrderTypeInfo = {
  code: string;
  title: string;
  requires_amount: boolean;
  allowed_roles: string[];
};
type Contact = {
  department: string;
  legal_basis: string;
  physical_address: string;
  postal_address: string;
  telephone: string[];
  email: string;
  portal: string;
};
type Certificate = {
  number: string;
  advocate_name: string;
  roll_number: string;
  issued_by: string;
  issued_at: string;
  status: string;
  valid_until: string | null;
};
type IntakeResult = { id: string; state: string; required_documents: string[] };

const API = "http://127.0.0.1:8000";
const roles = ["Complainant", "Registry", "Investigator", "ADR Officer", "Prosecutor", "Tribunal", "Enforcement"];
const roleMap: Record<string, string> = {
  Complainant: "COMPLAINANT",
  Registry: "REGISTRY",
  Investigator: "INVESTIGATOR",
  "ADR Officer": "ADR_OFFICER",
  Prosecutor: "PROSECUTOR",
  Tribunal: "TRIBUNAL",
  Enforcement: "ENFORCEMENT",
};
const fallbackGrounds: GroundInfo[] = [
  {
    code: "MISAPPROPRIATION_OR_NON_ACCOUNTING_OF_CLIENT_FUNDS",
    title: "Client funds or property not accounted for",
    description: "Client money is missing, mixed, or not remitted on request.",
    required_documents: ["Fee agreement", "Receipts and bank statements", "Written demand and reply"],
  },
  {
    code: "UNREASONABLE_OR_UNITEMIZED_FEES",
    title: "Unreasonable or unitemized fees",
    description: "Fees are excessive or charged without an itemized note.",
    required_documents: ["Fee agreement", "Itemized fee note", "Payment receipts"],
  },
  {
    code: "REFUSAL_OR_DELAY_IN_RELEASE_OF_FILE",
    title: "Refusal or delay in releasing a file",
    description: "The client's file is withheld after instruction ends.",
    required_documents: ["Termination notice", "Written requests and replies", "List of withheld documents"],
  },
];

function money(value: string) {
  return new Intl.NumberFormat("en-KE", {
    style: "currency",
    currency: "KES",
    maximumFractionDigits: 0,
  }).format(Number(value));
}

function labelFor(code: string, grounds: GroundInfo[]) {
  return grounds.find((ground) => ground.code === code)?.title ?? code.replaceAll("_", " ").toLowerCase();
}

async function asJson<T>(response: Response): Promise<T | null> {
  return response.ok ? (await response.json()) as T : null;
}

export function App() {
  const [view, setView] = useState<View>("workbench");
  const [role, setRole] = useState("Registry");
  const [selected, setSelected] = useState("C-GOLDEN");
  const [cases, setCases] = useState<CaseListItem[]>([]);
  const [caseData, setCaseData] = useState<CaseSummary | null>(null);
  const [complaint, setComplaint] = useState<ComplaintDetails | null>(null);
  const [ledger, setLedger] = useState<Ledger | null>(null);
  const [orders, setOrders] = useState<AccOrder[]>([]);
  const [events, setEvents] = useState<SyncEvent[]>([]);
  const [grounds, setGrounds] = useState<GroundInfo[]>(fallbackGrounds);
  const [orderTypes, setOrderTypes] = useState<OrderTypeInfo[]>([]);
  const [contact, setContact] = useState<Contact | null>(null);
  const [certificates, setCertificates] = useState<Certificate[]>([]);
  const [notice, setNotice] = useState("");
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [intake, setIntake] = useState({
    complainant_name: "",
    complainant_email: "",
    complainant_phone: "",
    respondent_advocate: "",
    respondent_firm: "",
    summary: "",
    remedy_requested: "",
    requested_amount: "",
  });
  const [intakeGrounds, setIntakeGrounds] = useState<string[]>([]);
  const [intakeFile, setIntakeFile] = useState<File | null>(null);
  const [workbenchFile, setWorkbenchFile] = useState<File | null>(null);
  const [intakeResult, setIntakeResult] = useState<IntakeResult | null>(null);
  const [orderForm, setOrderForm] = useState({
    order_type: "COMPENSATION",
    rationale: "",
    issued_by: "demo-officer",
    amount: "",
  });
  const [certForm, setCertForm] = useState({ advocate_name: "", roll_number: "", issued_by: "" });
  const [certLookup, setCertLookup] = useState("");
  const [foundCert, setFoundCert] = useState<Certificate | null>(null);
  const drawerCloseRef = useRef<HTMLButtonElement>(null);
  const syncTriggerRef = useRef<HTMLButtonElement>(null);

  function openDrawer() {
    setDrawerOpen(true);
  }

  function closeDrawer() {
    setDrawerOpen(false);
    setTimeout(() => syncTriggerRef.current?.focus(), 0);
  }

  useEffect(() => {
    if (!drawerOpen) return;
    drawerCloseRef.current?.focus();
    function onKeydown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        closeDrawer();
        return;
      }
      if (event.key !== "Tab") return;
      const focusables = Array.from(
        document.querySelectorAll<HTMLElement>(
          '.drawer button:not([disabled]), .drawer [href], .drawer input:not([disabled]), .drawer select:not([disabled]), .drawer textarea:not([disabled]), .drawer [tabindex]:not([tabindex="-1"])',
        ),
      );
      if (focusables.length === 0) {
        event.preventDefault();
        return;
      }
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
    window.addEventListener("keydown", onKeydown);
    return () => window.removeEventListener("keydown", onKeydown);
  }, [drawerOpen]);

  async function loadCases() {
    const result = await asJson<CaseListItem[]>(await fetch(`${API}/cases`));
    if (result) setCases(result);
  }

  async function load(id = selected) {
    const [caseResponse, ledgerResponse, complaintResponse, ordersResponse] = await Promise.all([
      fetch(`${API}/cases/${id}`),
      fetch(`${API}/cases/${id}/ledger`),
      fetch(`${API}/complaints/${id}/details`),
      fetch(`${API}/cases/${id}/orders`),
    ]);
    const [caseResult, ledgerResult, complaintResult, ordersResult] = await Promise.all([
      asJson<CaseSummary>(caseResponse),
      asJson<Ledger>(ledgerResponse),
      asJson<ComplaintDetails>(complaintResponse),
      asJson<AccOrder[]>(ordersResponse),
    ]);
    if (caseResult) setCaseData(caseResult);
    setLedger(ledgerResult);
    setComplaint(complaintResult);
    setOrders(ordersResult ?? []);
  }

  async function loadEvents() {
    const result = await asJson<SyncEvent[]>(await fetch(`${API}/events`));
    if (result) setEvents(result);
  }

  async function loadReferenceData() {
    const [groundResult, orderResult, contactResult, certResult] = await Promise.all([
      asJson<GroundInfo[]>(await fetch(`${API}/grounds`)),
      asJson<OrderTypeInfo[]>(await fetch(`${API}/reference/orders`)),
      asJson<Contact>(await fetch(`${API}/reference/contact`)),
      asJson<Certificate[]>(await fetch(`${API}/certificates`)),
    ]);
    if (groundResult) setGrounds(groundResult);
    if (orderResult) setOrderTypes(orderResult);
    if (contactResult) setContact(contactResult);
    if (certResult) setCertificates(certResult);
  }

  useEffect(() => {
    void loadCases();
    void loadEvents();
    void loadReferenceData();
  }, []);

  useEffect(() => {
    void load(selected);
  }, [selected]);

  async function transition(action: string) {
    const response = await fetch(`${API}/cases/${selected}/transitions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, actor_id: "demo-user", actor_role: roleMap[role] }),
    });
    if (!response.ok) {
      const body = await response.json();
      setNotice(body.detail);
    } else {
      setNotice("Action completed. The case audit log has been updated.");
      await load();
      await loadCases();
      await loadEvents();
    }
  }

  async function verifyEntry(sourceEvidenceId: string) {
    const response = await fetch(
      `${API}/ledger/${encodeURIComponent(sourceEvidenceId)}/verify?case_id=${selected}&verified_by=demo-officer`,
      { method: "POST" },
    );
    if (response.ok) {
      setNotice("Receipt verified by a named officer.");
      await load();
    }
  }

  async function uploadEvidence(
    caseId: string,
    file: File,
    evidenceId = `EV-${caseId}-${Date.now().toString(36).toUpperCase()}`,
  ) {
    const form = new FormData();
    form.append("evidence_id", evidenceId);
    form.append("uploaded_by", "complainant");
    form.append("file", file);
    const response = await fetch(`${API}/cases/${caseId}/evidence`, { method: "POST", body: form });
    return response.ok;
  }

  async function attachWorkbenchEvidence(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!workbenchFile) return;
    const uploaded = await uploadEvidence(selected, workbenchFile);
    setNotice(uploaded ? "Document added to the case evidence record." : "Unable to upload the document.");
    if (uploaded) {
      setWorkbenchFile(null);
      await load();
    }
  }

  async function submitIntake(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const response = await fetch(`${API}/complaints/intake`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ...intake,
        grounds: intakeGrounds,
        requested_amount: intake.requested_amount ? Number(intake.requested_amount) : null,
      }),
    });
    const result = await asJson<IntakeResult & { detail?: string }>(response);
    if (!result || !result.id) {
      setNotice(result?.detail ?? "Unable to file the complaint. Check the required fields.");
      return;
    }
    if (intakeFile) await uploadEvidence(result.id, intakeFile);
    setIntakeResult(result);
    setNotice(`Complaint filed as ${result.id}. Attach any remaining documents in the workbench.`);
    await loadCases();
    await loadEvents();
  }

  async function issueOrder(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const response = await fetch(`${API}/cases/${selected}/orders`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        order_type: orderForm.order_type,
        rationale: orderForm.rationale,
        issued_by: orderForm.issued_by,
        actor_role: roleMap[role],
        amount: orderForm.amount ? Number(orderForm.amount) : null,
      }),
    });
    const result = await asJson<{ detail?: string }>(response);
    setNotice(result?.detail ?? "Direct order issued and added to the case record.");
    if (response.ok) {
      setOrderForm({ ...orderForm, rationale: "", amount: "" });
      await load();
      await loadEvents();
    }
  }

  async function issueCertificate(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const response = await fetch(`${API}/certificates`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(certForm),
    });
    const result = await asJson<{ detail?: string }>(response);
    setNotice(result?.detail ?? "Certificate of good standing issued.");
    if (response.ok) {
      setCertForm({ advocate_name: "", roll_number: "", issued_by: "" });
      await loadReferenceData();
    }
  }

  async function lookupCertificate(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const response = await fetch(`${API}/certificates/${encodeURIComponent(certLookup.trim())}`);
    const result = await asJson<Certificate & { detail?: string }>(response);
    setFoundCert(response.ok ? result : null);
    if (!response.ok) setNotice(result?.detail ?? "Certificate not found.");
  }

  const missing = [
    !caseData?.flags.includes("ledger_reviewed") && "Ledger reviewed",
    !caseData?.flags.includes("no_unverified_figures") && "Low-confidence figures resolved",
    !caseData?.flags.includes("charges_approved") && "Charge sheet approved",
    !caseData?.flags.includes("affidavit_sworn") && "Affidavit sworn",
  ].filter(Boolean) as string[];

  const activeOrder = orderTypes.find((item) => item.code === orderForm.order_type);

  return (
    <>
      <a className="skip-link" href="#main">Skip to main content</a>
      <header className="topbar" role="banner">
        <div className="brand" aria-label="ACC Case Workbench">ACC <span>Case Workbench</span></div>
        <nav className="main-nav" aria-label="Sections">
          {([
            ["workbench", "Case workbench"],
            ["file", "File complaint"],
            ["guidance", "Grounds & documents"],
            ["standing", "Good standing"],
          ] as [View, string][]).map(([id, text]) => (
            <button
              key={id}
              className={view === id ? "nav-link active" : "nav-link"}
              type="button"
              aria-current={view === id ? "page" : undefined}
              onClick={() => { setView(id); setNotice(""); }}
            >
              {text}
            </button>
          ))}
        </nav>
        <div className="role-control">
          <label htmlFor="role">View as</label>
          <select id="role" value={role} onChange={(event) => setRole(event.target.value)}>
            {roles.map((item) => <option key={item}>{item}</option>)}
          </select>
        </div>
        <button className="secondary topbar-sync" type="button" ref={syncTriggerRef} aria-expanded={drawerOpen} onClick={openDrawer}>
          Sync drawer
        </button>
      </header>

      <main id="main" className={view === "workbench" ? "shell" : "page"}>
        {view === "workbench" && (
          <>
            <aside className="case-list" aria-label="Cases">
              <p className="case-list-title">Cases</p>
              <nav>
                {cases.map((item) => (
                  <button
                    className={selected === item.id ? "case-link active" : "case-link"}
                    key={item.id}
                    type="button"
                    aria-current={selected === item.id ? "page" : undefined}
                    onClick={() => setSelected(item.id)}
                  >
                    <strong>{item.id}</strong>
                    <span>{item.respondent_firm ?? "No respondent recorded"}</span>
                  </button>
                ))}
              </nav>
            </aside>

            <section className="content">
              <div className="phase">
                <span className="phase-current">{caseData?.state ?? "Loading"}</span>
              </div>
              <h1>{selected}</h1>
              <p className="lede">
                {complaint
                  ? `${complaint.respondent.advocate} · ${complaint.remedy_requested}`
                  : "Loading complaint details…"}
              </p>

              <div className="grid">
                <div className="stack">
                  <section className="panel" aria-labelledby="complaint-heading">
                    <h2 id="complaint-heading">Complaint on file</h2>
                    {complaint ? (
                      <>
                        <dl className="facts">
                          <div><dt>Complainant</dt><dd>{complaint.complainant.name}</dd></div>
                          <div><dt>Respondent</dt><dd>{complaint.respondent.advocate} / {complaint.respondent.firm}</dd></div>
                          <div><dt>Submitted</dt><dd>{new Date(complaint.submitted_at).toLocaleString()}</dd></div>
                        </dl>
                        <h3>Grounds</h3>
                        <ul>{complaint.grounds.map((ground) => <li key={ground}>{labelFor(ground, grounds)}</li>)}</ul>
                        <h3>Summary</h3>
                        <p>{complaint.summary}</p>
                        <h3>Supporting documents</h3>
                        <ul className="checklist">
                          {complaint.required_documents.map((document) => {
                            const uploaded = complaint.documents_on_file.some((item) =>
                              item.filename.toLowerCase().includes(document.split(" ")[0].toLowerCase()),
                            );
                            return (
                              <li key={document}>
                                <span aria-hidden="true">{uploaded ? "✓" : "○"}</span> {document}
                              </li>
                            );
                          })}
                        </ul>
                        {complaint.documents_on_file.length > 0 && (
                          <p className="file-list">
                            On file: {complaint.documents_on_file.map((item) => item.filename).join(", ")}
                          </p>
                        )}
                        <form className="compact-form evidence-form" onSubmit={attachWorkbenchEvidence}>
                          <label htmlFor="workbench-evidence">Add another document</label>
                          <input
                            id="workbench-evidence"
                            type="file"
                            onChange={(event) => setWorkbenchFile(event.target.files?.[0] ?? null)}
                          />
                          <button type="submit" disabled={!workbenchFile}>Attach document</button>
                        </form>
                      </>
                    ) : <p>No complaint details have been recorded for this case.</p>}
                  </section>

                  <section className="panel" aria-labelledby="ledger-heading">
                    <h2 id="ledger-heading">Client-funds ledger</h2>
                    {ledger ? (
                      <>
                        <dl className="totals">
                          <div><dt>Received</dt><dd>{money(ledger.received)}</dd></div>
                          <div><dt>Accounted</dt><dd>{money(ledger.accounted)}</dd></div>
                          <div className="gap"><dt>Unaccounted gap</dt><dd>{money(ledger.unaccounted_gap)}</dd></div>
                        </dl>
                        {ledger.needs_human_review && (
                          <div className="review" role="status">
                            <h3>Needs review</h3>
                            {ledger.pending_review.map((entry) => (
                              <div className="review-row" key={entry.source_evidence_id}>
                                <span>{entry.source_evidence_id} · {money(entry.amount)}</span>
                                {(role === "Investigator" || role === "Registry") && (
                                  <button type="button" onClick={() => verifyEntry(entry.source_evidence_id)}>Verify</button>
                                )}
                              </div>
                            ))}
                          </div>
                        )}
                      </>
                    ) : <p>Loading ledger…</p>}
                  </section>
                </div>

                <div className="stack">
                  <section className="panel" aria-labelledby="action-heading">
                    <h2 id="action-heading">Next action</h2>
                    {role === "Registry" && (
                      <>
                        <button type="button" onClick={() => transition("register")}>Register complaint</button>
                        <button className="secondary" type="button" onClick={() => transition("redirect")}>Redirect out of mandate</button>
                      </>
                    )}
                    {role === "Investigator" && (
                      <>
                        <button type="button" onClick={() => transition("issue_notice")}>Issue notice to advocate</button>
                        <button className="secondary" type="button" onClick={() => transition("begin_investigation")}>Begin investigation</button>
                      </>
                    )}
                    {role === "ADR Officer" && (
                      <>
                        <button type="button" onClick={() => transition("refer_adr")}>Refer to IHADR</button>
                        <button className="secondary" type="button" onClick={() => transition("settle")}>Record settlement</button>
                      </>
                    )}
                    {role === "Prosecutor" && (
                      <>
                        <button type="button" onClick={() => transition("file_charges")}>File charges at ADT</button>
                        {missing.length > 0 && (
                          <div className="warning"><h3>Charges are blocked</h3><ul>{missing.map((item) => <li key={item}>{item}</li>)}</ul></div>
                        )}
                      </>
                    )}
                    {role === "Tribunal" && (
                      <>
                        <button type="button" onClick={() => transition("take_plea")}>Record plea</button>
                        <button className="secondary" type="button" onClick={() => transition("determine")}>Sign ruling</button>
                      </>
                    )}
                    {role === "Complainant" && <p>You can submit evidence and track the complaint.</p>}
                    <p className="notice" aria-live="polite">{notice}</p>
                  </section>

                  <section className="panel" aria-labelledby="orders-heading">
                    <h2 id="orders-heading">Direct orders</h2>
                    {(role === "Investigator" || role === "ADR Officer" || role === "Enforcement") && (
                      <form className="compact-form" onSubmit={issueOrder}>
                        <label htmlFor="order-type">Order</label>
                        <select
                          id="order-type"
                          value={orderForm.order_type}
                          onChange={(event) => setOrderForm({ ...orderForm, order_type: event.target.value })}
                        >
                          {orderTypes
                            .filter((item) => item.allowed_roles.includes(roleMap[role]))
                            .map((item) => <option key={item.code} value={item.code}>{item.title}</option>)}
                        </select>
                        {activeOrder?.requires_amount && (
                          <>
                            <label htmlFor="order-amount">Amount (KSh, maximum 100,000)</label>
                            <input
                              id="order-amount"
                              type="number"
                              min="1"
                              max="100000"
                              value={orderForm.amount}
                              onChange={(event) => setOrderForm({ ...orderForm, amount: event.target.value })}
                            />
                          </>
                        )}
                        <label htmlFor="order-rationale">Rationale</label>
                        <textarea
                          id="order-rationale"
                          rows={3}
                          value={orderForm.rationale}
                          onChange={(event) => setOrderForm({ ...orderForm, rationale: event.target.value })}
                          required
                        />
                        <label htmlFor="order-issued-by">Issued by</label>
                        <input
                          id="order-issued-by"
                          value={orderForm.issued_by}
                          onChange={(event) => setOrderForm({ ...orderForm, issued_by: event.target.value })}
                          required
                        />
                        <button type="submit">Issue order</button>
                      </form>
                    )}
                    <ul className="order-list">
                      {orders.map((order) => (
                        <li key={order.id}>
                          <strong>{orderTypes.find((item) => item.code === order.order_type)?.title ?? order.order_type}</strong>
                          <span>{order.amount ? money(order.amount) : "No amount stated"}</span>
                          <span>{order.rationale}</span>
                        </li>
                      ))}
                      {orders.length === 0 && <li>No orders issued for this case.</li>}
                    </ul>
                  </section>
                </div>
              </div>
            </section>
          </>
        )}

        {view === "file" && (
          <section className="content wide">
            <h1>File a complaint</h1>
            <p className="lede">
              Complete the ACC Help Form details below. Attach the documents listed for your chosen grounds.
            </p>
            <form className="intake-form" onSubmit={submitIntake}>
              <fieldset>
                <legend>1. Complainant</legend>
                <label htmlFor="complainant-name">Full name</label>
                <input id="complainant-name" required value={intake.complainant_name}
                  onChange={(event) => setIntake({ ...intake, complainant_name: event.target.value })} />
                <label htmlFor="complainant-email">Email</label>
                <input id="complainant-email" type="email" required value={intake.complainant_email}
                  onChange={(event) => setIntake({ ...intake, complainant_email: event.target.value })} />
                <label htmlFor="complainant-phone">Telephone</label>
                <input id="complainant-phone" required value={intake.complainant_phone}
                  onChange={(event) => setIntake({ ...intake, complainant_phone: event.target.value })} />
              </fieldset>

              <fieldset>
                <legend>2. Advocate or firm complained against</legend>
                <label htmlFor="respondent-advocate">Advocate's name</label>
                <input id="respondent-advocate" required value={intake.respondent_advocate}
                  onChange={(event) => setIntake({ ...intake, respondent_advocate: event.target.value })} />
                <label htmlFor="respondent-firm">Firm (if any)</label>
                <input id="respondent-firm" value={intake.respondent_firm}
                  onChange={(event) => setIntake({ ...intake, respondent_firm: event.target.value })} />
              </fieldset>

              <fieldset>
                <legend>3. Grounds of misconduct</legend>
                <div className="check-grid">
                  {grounds.map((ground) => (
                    <label className="check-option" key={ground.code}>
                      <input
                        type="checkbox"
                        checked={intakeGrounds.includes(ground.code)}
                        onChange={(event) => setIntakeGrounds(
                          event.target.checked
                            ? [...intakeGrounds, ground.code]
                            : intakeGrounds.filter((code) => code !== ground.code),
                        )}
                      />
                      <span>{ground.title}</span>
                    </label>
                  ))}
                </div>
              </fieldset>

              <fieldset>
                <legend>4. Summary and remedy</legend>
                <label htmlFor="summary">What happened? (at least 20 characters)</label>
                <textarea id="summary" rows={5} minLength={20} required value={intake.summary}
                  onChange={(event) => setIntake({ ...intake, summary: event.target.value })} />
                <label htmlFor="remedy">Remedy requested</label>
                <input id="remedy" required value={intake.remedy_requested}
                  onChange={(event) => setIntake({ ...intake, remedy_requested: event.target.value })} />
                <label htmlFor="requested-amount">Amount claimed (optional, KSh)</label>
                <input id="requested-amount" type="number" min="0" value={intake.requested_amount}
                  onChange={(event) => setIntake({ ...intake, requested_amount: event.target.value })} />
                <p className="hint">ACC may award compensation or reimbursement of up to KSh 100,000.</p>
              </fieldset>

              <fieldset>
                <legend>5. Supporting evidence</legend>
                <label htmlFor="evidence-file">Attach one document now (optional)</label>
                <input id="evidence-file" type="file"
                  onChange={(event) => setIntakeFile(event.target.files?.[0] ?? null)} />
                <p className="hint">You can add more documents later in the case workbench.</p>
              </fieldset>

              <button type="submit">Submit complaint</button>
              <p className="notice" aria-live="polite">{notice}</p>
            </form>

            {intakeResult && (
              <section className="panel success" aria-labelledby="intake-result-heading">
                <h2 id="intake-result-heading">Complaint filed: {intakeResult.id}</h2>
                <p>State: {intakeResult.state}. Keep this reference to track your complaint.</p>
                <h3>Documents to provide</h3>
                <ul>{intakeResult.required_documents.map((document) => <li key={document}>{document}</li>)}</ul>
                <button type="button" onClick={() => { setSelected(intakeResult.id); setView("workbench"); }}>
                  Open in workbench
                </button>
              </section>
            )}
          </section>
        )}

        {view === "guidance" && (
          <section className="content wide">
            <h1>Grounds of misconduct and required documents</h1>
            <p className="lede">Use this guide to prepare the ACC Help Form and your evidence bundle.</p>
            <div className="guidance-grid">
              {grounds.map((ground) => (
                <section className="panel" key={ground.code} aria-labelledby={`ground-${ground.code}`}>
                  <h2 id={`ground-${ground.code}`}>{ground.title}</h2>
                  <p>{ground.description}</p>
                  <h3>Usually required</h3>
                  <ul>{ground.required_documents.map((document) => <li key={document}>{document}</li>)}</ul>
                </section>
              ))}
            </div>
            <section className="panel" aria-labelledby="relationship-heading">
              <h2 id="relationship-heading">Advocate–client relationship</h2>
              <p>
                A client is entitled to a clear written fee agreement, an itemized fee note,
                proper accounting of money held on their behalf, and release of their file
                when instructions end. Keep copies of agreements, receipts and correspondence;
                these are the records the ACC uses when reviewing a complaint.
              </p>
            </section>

            <section className="panel" aria-labelledby="contact-heading">
              <h2 id="contact-heading">Official contact details</h2>
              {contact ? (
                <dl className="facts">
                  <div><dt>Department</dt><dd>{contact.department}</dd></div>
                  <div><dt>Legal basis</dt><dd>{contact.legal_basis}</dd></div>
                  <div><dt>Physical address</dt><dd>{contact.physical_address}</dd></div>
                  <div><dt>Postal address</dt><dd>{contact.postal_address}</dd></div>
                  <div><dt>Telephone</dt><dd>{contact.telephone.join(" / ")}</dd></div>
                  <div><dt>Email</dt><dd><a href={`mailto:${contact.email}`}>{contact.email}</a></dd></div>
                  <div><dt>Portal</dt><dd><a href={contact.portal}>{contact.portal}</a></dd></div>
                </dl>
              ) : <p>Loading contact details…</p>}
            </section>
          </section>
        )}

        {view === "standing" && (
          <section className="content wide">
            <h1>Certificates of good standing</h1>
            <p className="lede">Issue and verify local demonstration certificates for advocates.</p>
            <div className="grid">
              <section className="panel" aria-labelledby="cert-issue-heading">
                <h2 id="cert-issue-heading">Issue a certificate</h2>
                <form className="compact-form" onSubmit={issueCertificate}>
                  <label htmlFor="cert-name">Advocate name</label>
                  <input id="cert-name" required value={certForm.advocate_name}
                    onChange={(event) => setCertForm({ ...certForm, advocate_name: event.target.value })} />
                  <label htmlFor="cert-roll">Roll number</label>
                  <input id="cert-roll" required value={certForm.roll_number}
                    onChange={(event) => setCertForm({ ...certForm, roll_number: event.target.value })} />
                  <label htmlFor="cert-issued-by">Issued by</label>
                  <input id="cert-issued-by" required value={certForm.issued_by}
                    onChange={(event) => setCertForm({ ...certForm, issued_by: event.target.value })} />
                  <button type="submit">Issue certificate</button>
                </form>
              </section>

              <section className="panel" aria-labelledby="cert-lookup-heading">
                <h2 id="cert-lookup-heading">Verify a certificate</h2>
                <form className="compact-form" onSubmit={lookupCertificate}>
                  <label htmlFor="cert-number">Certificate number</label>
                  <input id="cert-number" required value={certLookup}
                    onChange={(event) => setCertLookup(event.target.value)} />
                  <button type="submit">Look up</button>
                </form>
                {foundCert && (
                  <div className="review" role="status">
                    <h3>{foundCert.number}</h3>
                    <p>{foundCert.advocate_name} · Roll {foundCert.roll_number} · {foundCert.status}</p>
                  </div>
                )}
              </section>
            </div>
            <section className="panel" aria-labelledby="cert-list-heading">
              <h2 id="cert-list-heading">Issued certificates</h2>
              <ul className="order-list">
                {certificates.map((certificate) => (
                  <li key={certificate.number}>
                    <strong>{certificate.number}</strong>
                    <span>{certificate.advocate_name} · {certificate.roll_number}</span>
                    <span>{certificate.status}</span>
                  </li>
                ))}
                {certificates.length === 0 && <li>No certificates issued yet.</li>}
              </ul>
              <p className="notice" aria-live="polite">{notice}</p>
            </section>
          </section>
        )}
      </main>

      {drawerOpen && (
        <div className="drawer-backdrop" onMouseDown={(event) => {
          if (event.target === event.currentTarget) closeDrawer();
        }}>
          <aside className="drawer" role="dialog" aria-modal="true" aria-labelledby="sync-heading">
            <button className="drawer-close" type="button" ref={drawerCloseRef} aria-label="Close sync drawer" onClick={closeDrawer}>×</button>
            <h2 id="sync-heading">Mock agency sync</h2>
            <p>These are local demonstration events, not live government connections.</p>
            <ol className="event-list" aria-live="polite">
              {events.map((event) => (
                <li key={event.id}><strong>{event.adapter}</strong><span>{event.event_type}</span></li>
              ))}
              {events.length === 0 && <li>No sync events yet</li>}
            </ol>
          </aside>
        </div>
      )}
    </>
  );
}

const rootElement = document.getElementById("root");
if (rootElement) {
  createRoot(rootElement).render(<React.StrictMode><App /></React.StrictMode>);
}
