import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

type CaseSummary = { id: string; state: string; flags: string[]; audit: unknown[] };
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

const API = "http://127.0.0.1:8000";
const roles = ["Complainant", "Registry", "Investigator", "Prosecutor", "Tribunal"];
const caseIds = ["C-GOLDEN", "C-B", "C-C", "C-IHADR"];

function money(value: string) {
  return new Intl.NumberFormat("en-KE", { style: "currency", currency: "KES", maximumFractionDigits: 0 })
    .format(Number(value));
}

function App() {
  const [role, setRole] = useState("Registry");
  const [selected, setSelected] = useState("C-GOLDEN");
  const [caseData, setCaseData] = useState<CaseSummary | null>(null);
  const [ledger, setLedger] = useState<Ledger | null>(null);
  const [events, setEvents] = useState<SyncEvent[]>([]);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [notice, setNotice] = useState("");
  const drawerCloseRef = useRef<HTMLButtonElement>(null);
  const syncTriggerRef = useRef<HTMLButtonElement>(null);

  function openDrawer() {
    setDrawerOpen(true);
  }

  function closeDrawer() {
    setDrawerOpen(false);
    // Return focus to the trigger once the drawer has unmounted.
    setTimeout(() => syncTriggerRef.current?.focus(), 0);
  }

  useEffect(() => {
    if (!drawerOpen) return;
    drawerCloseRef.current?.focus();
    function onKeydown(event: KeyboardEvent) {
      if (event.key === "Escape") closeDrawer();
    }
    window.addEventListener("keydown", onKeydown);
    return () => window.removeEventListener("keydown", onKeydown);
  }, [drawerOpen]);

  async function load(id = selected) {
    const [caseResponse, ledgerResponse] = await Promise.all([
      fetch(`${API}/cases/${id}`),
      fetch(`${API}/cases/${id}/ledger`),
    ]);
    if (caseResponse.ok) setCaseData(await caseResponse.json());
    if (ledgerResponse.ok) setLedger(await ledgerResponse.json());
  }

  async function loadEvents() {
    const response = await fetch(`${API}/events`);
    if (response.ok) setEvents(await response.json());
  }

  useEffect(() => { void load(selected); void loadEvents(); }, [selected]);

  async function transition(action: string) {
    const roleMap: Record<string, string> = {
      Registry: "REGISTRY",
      Investigator: "INVESTIGATOR",
      Prosecutor: "PROSECUTOR",
      Tribunal: "TRIBUNAL",
    };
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

  const missing = [
    !caseData?.flags.includes("ledger_reviewed") && "Ledger reviewed",
    !caseData?.flags.includes("no_unverified_figures") && "Low-confidence figures resolved",
    !caseData?.flags.includes("charges_approved") && "Charge sheet approved",
    !caseData?.flags.includes("affidavit_sworn") && "Affidavit sworn",
  ].filter(Boolean);

  return (
    <>
      <a className="skip-link" href="#main">Skip to main content</a>
      <header className="topbar" role="banner">
        <div className="brand" aria-label="ACC Case Workbench">ACC <span>Case Workbench</span></div>
        <div className="role-control">
          <label htmlFor="role">View as</label>
          <select id="role" value={role} onChange={(event) => setRole(event.target.value)}>
            {roles.map((item) => <option key={item}>{item}</option>)}
          </select>
        </div>
        <button className="secondary" type="button" ref={syncTriggerRef} aria-expanded={drawerOpen} onClick={openDrawer}>
          Sync drawer
        </button>
      </header>

      <main id="main" className="shell">
        <aside className="case-list" aria-label="Cases">
          <h2>Cases</h2>
          <nav>
            {caseIds.map((id) => (
              <button className={selected === id ? "case-link active" : "case-link"} key={id}
                type="button" aria-current={selected === id ? "page" : undefined}
                onClick={() => setSelected(id)}>
                <strong>{id}</strong>
                <span>{id === "C-GOLDEN" ? "Misappropriation" : id === "C-B" ? "Needs review" : id === "C-C" ? "Fee dispute" : "Settlement"}</span>
              </button>
            ))}
          </nav>
        </aside>

        <section className="content">
          <div className="phase">
            <span className="phase-current">{caseData?.state || "Loading"}</span>
          </div>
          <h1>{selected}</h1>
          <p className="lede">
            {selected === "C-GOLDEN" ? "Land-sale proceeds and remittance reconciliation" :
             selected === "C-B" ? "Statement reconciliation with one unclear receipt" :
             selected === "C-C" ? "Advocate-client fee quantum dispute" : "Delayed file release settlement"}
          </p>

          <div className="grid">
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
                          {role === "Investigator" || role === "Registry" ? (
                            <button type="button" onClick={() => verifyEntry(entry.source_evidence_id)}>Verify</button>
                          ) : null}
                        </div>
                      ))}
                    </div>
                  )}
                </>
              ) : <p>Loading ledger…</p>}
            </section>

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
                  <button type="button" onClick={() => transition("issue_notice")}>Issue notice</button>
                  <button className="secondary" type="button" onClick={() => transition("begin_investigation")}>Begin investigation</button>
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
          </div>
        </section>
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

createRoot(document.getElementById("root")!).render(<React.StrictMode><App /></React.StrictMode>);
