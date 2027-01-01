import * as React from "react";
import { useNavigate } from "react-router-dom";
import {
  Clock, Shield, CheckCircle2, Calendar, ArrowRight,
  RotateCcw, Download, Eye,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  fetchCases, fetchCase, fetchLedger, fetchEvidence,
  verifyEvidence, fetchEvents, syncCase,
  createDemoSession, DEMO_ROLE_KEY, DEMO_TOKEN_KEY,
  CaseSummary, CaseDetail, Ledger, EvidenceItem, SyncEvent,
} from "@/lib/api";

const ROLES = [
  { value: "INVESTIGATOR", label: "Investigator" },
  { value: "REGISTRY", label: "Registry" },
  { value: "ADR_OFFICER", label: "ADR officer" },
  { value: "PROSECUTOR", label: "Prosecutor" },
  { value: "TRIBUNAL", label: "Tribunal" },
  { value: "ENFORCEMENT", label: "Enforcement" },
  { value: "COMPLAINANT", label: "Complainant" },
  { value: "SUPERADMIN", label: "Superadmin" },
];

const STATE_LABELS: Record<string, string> = {
  SUBMITTED: "Submitted", REGISTERED: "Registered",
  REDIRECTED: "Redirected · Out of mandate", NOTICE_ISSUED: "Notice issued",
  UNDER_INVESTIGATION: "Under investigation", ADR: "ADR",
  CHARGES_FILED: "Charges filed", PLEA_HEARING: "Plea hearing",
  DETERMINED: "Determined", APPEAL_WINDOW: "Appeal window",
  CLOSED: "Closed", CLOSED_SETTLED: "Closed (settled)",
};

const STATE_VARIANT: Record<string, string> = {
  SUBMITTED: "submitted", REGISTERED: "submitted",
  REDIRECTED: "action-required", NOTICE_ISSUED: "notice-issued",
  UNDER_INVESTIGATION: "under-review", ADR: "under-review",
  CHARGES_FILED: "hearing", PLEA_HEARING: "hearing",
  DETERMINED: "decided", APPEAL_WINDOW: "under-review",
  CLOSED: "closed", CLOSED_SETTLED: "closed",
};

export function OfficerWorkbench() {
  const navigate = useNavigate();
  const triggerRef = React.useRef<HTMLButtonElement>(null);
  const closeRef = React.useRef<HTMLButtonElement>(null);
  const [cases, setCases] = React.useState<CaseSummary[]>([]);
  const [selected, setSelected] = React.useState<CaseSummary | null>(null);
  const [detail, setDetail] = React.useState<CaseDetail | null>(null);
  const [ledger, setLedger] = React.useState<Ledger | null>(null);
  const [evidence, setEvidence] = React.useState<EvidenceItem[]>([]);
  const [events, setEvents] = React.useState<SyncEvent[]>([]);
  const [role, setRole] = React.useState(
    window.sessionStorage.getItem(DEMO_ROLE_KEY) || "INVESTIGATOR",
  );
  const [syncOpen, setSyncOpen] = React.useState(false);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (!syncOpen && triggerRef.current) triggerRef.current.focus();
  }, [syncOpen]);
  React.useEffect(() => {
    if (syncOpen && closeRef.current) closeRef.current.focus();
  }, [syncOpen]);

  React.useEffect(() => {
    if (!window.sessionStorage.getItem(DEMO_TOKEN_KEY)) {
      navigate("/sign-in");
      return;
    }
    fetchCases()
      .then((data) => { setCases(data); if (data.length > 0) openCase(data[0]); })
      .catch(() => setError("Unable to load seeded cases"))
      .finally(() => setLoading(false));
  }, [navigate]);

  const handleRoleChange = async (nextRole: string) => {
    setError(null);
    try {
      const session = await createDemoSession(nextRole);
      window.sessionStorage.setItem(DEMO_TOKEN_KEY, session.access_token);
      window.sessionStorage.setItem(DEMO_ROLE_KEY, session.actor.role);
      if (nextRole === "COMPLAINANT") {
        navigate("/dashboard");
      } else if (nextRole === "REGISTRY") {
        navigate("/staff");
      } else {
        setRole(nextRole);
      }
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to change demo role");
    }
  };

  const openCase = async (caseData: CaseSummary) => {
    setSelected(caseData);
    try {
      const [d, l, e, ev] = await Promise.all([
        fetchCase(caseData.id), fetchLedger(caseData.id),
        fetchEvidence(caseData.id), fetchEvents(),
      ]);
      setDetail(d); setLedger(l); setEvidence(e); setEvents(ev);
    } catch { setError("Unable to load case details"); }
  };

  const handleVerifyEvidence = async (evidenceId: string) => {
    if (!selected) return;
    try {
      await verifyEvidence(selected.id, evidenceId);
      setEvidence(await fetchEvidence(selected.id));
      setLedger(await fetchLedger(selected.id));
    } catch { setError("Evidence verification failed"); }
  };

  const handleSync = async (adapter: string, eventType: string) => {
    if (!selected) return;
    try {
      await syncCase(selected.id, adapter, eventType);
      setEvents(await fetchEvents());
    } catch { setError("Sync failed"); }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (!syncOpen) return;
    if (e.key === "Escape") { setSyncOpen(false); return; }
    if (e.key === "Tab") {
      const dialog = e.currentTarget as HTMLElement;
      const focusable = dialog.querySelectorAll(
        "button, [href], input, select, textarea, [tabindex]:not([tabindex='-1'])",
      );
      const first = focusable[0] as HTMLElement;
      const last = focusable[focusable.length - 1] as HTMLElement;
      if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault(); first.focus();
      } else if (e.shiftKey && document.activeElement === first) {
        e.preventDefault(); last.focus();
      }
    }
  };

  const gap = ledger ? Number(ledger.received) - Number(ledger.accounted) : 0;

  return (
    <div className="space-y-6">
      <section
        className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5"
        aria-label="Workbench controls"
      >
        <div className="flex flex-col gap-5 xl:flex-row xl:items-center xl:justify-between">
          <div>
            <p className="eyebrow">Case operations</p>
            <h1 className="mt-2 font-serif text-2xl font-bold text-navy-900">Case workbench</h1>
            <p className="mb-0 mt-1 text-sm text-slate-600">
              Review case records, evidence, ledger entries, and audit history.
            </p>
          </div>
          <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-end">
            <label className="min-w-48 space-y-1 text-sm font-semibold text-navy-900">
              <span>Demo role</span>
              <select value={role} onChange={(e) => void handleRoleChange(e.target.value)} className="input border-slate-300 text-sm" aria-label="Demo role">
                {ROLES.map((r) => (
                  <option key={r.value} value={r.value}>{r.label}</option>
                ))}
              </select>
              <span className="block text-xs font-normal text-slate-600">
                Demo only; this does not verify staff identity.
              </span>
            </label>
            <div className="flex flex-wrap gap-2">
              <Button ref={triggerRef} onClick={() => setSyncOpen((o) => !o)} aria-label="sync drawer">
                <RotateCcw size={16} className="mr-2" />
                {syncOpen ? "Close sync drawer" : "Open sync drawer"}
              </Button>
              <Button onClick={() => navigate("/complaints/new")} variant="secondary">File complaint</Button>
            </div>
          </div>
        </div>
      </section>

      <section aria-label="Case records">
        {loading ? (
          <div className="portal-panel flex h-64 flex-col items-center justify-center">
            <p className="text-slate-600">Loading workbench…</p>
          </div>
        ) : error ? (
          <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
            <p className="text-amber-800 text-sm">{error}</p>
          </div>
        ) : (
          <div className="grid gap-5 xl:grid-cols-12">
            <section className="space-y-3 xl:col-span-4" aria-labelledby="case-list-heading">
              <div className="flex items-end justify-between gap-3">
                <div>
                  <p className="eyebrow">Work queue</p>
                  <h2 id="case-list-heading" className="mt-1 font-serif text-xl font-bold text-navy-900">Cases</h2>
                </div>
                <span className="text-sm text-slate-600">{cases.length} records</span>
              </div>
              {cases.map((c) => {
                const isSelected = selected?.id === c.id;
                return (
                  <Button key={c.id} onClick={() => openCase(c)} variant={isSelected ? "default" : "ghost"} className={`h-auto w-full justify-start rounded-xl border p-4 text-left ${isSelected ? "border-teal-300 bg-teal-50" : "border-slate-200 bg-white hover:bg-slate-50"}`}>
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="break-all font-bold text-navy-900">{c.id}</span>
                        <Badge variant={(STATE_VARIANT[c.state] || "submitted") as any}>{STATE_LABELS[c.state] || c.state}</Badge>
                      </div>
                      <span className="mt-2 block text-xs text-slate-600">
                        {c.respondent_advocate
                          ? `Respondent: ${c.respondent_advocate}${c.respondent_firm ? ` · ${c.respondent_firm}` : ""}`
                          : "Respondent not recorded"}
                      </span>
                    </div>
                  </Button>
                );
              })}
              {cases.length === 0 && (
                <p className="rounded-xl border border-dashed border-slate-300 bg-white p-5 text-sm text-slate-600">
                  No cases are available in this demo queue.
                </p>
              )}
              <div className="flex flex-wrap gap-2 border-t border-slate-200 pt-4">
                <Button onClick={() => navigate("/complaints/new")} variant="ghost" className="w-full"><ArrowRight size={16} className="mr-2" /> File new complaint</Button>
                <Button onClick={() => navigate("/grounds")} variant="ghost" className="w-full">Grounds & documents</Button>
                <Button onClick={() => navigate("/certificates")} variant="ghost" className="w-full">Good standing</Button>
              </div>
            </section>
            {selected && (
              <section className="space-y-5 xl:col-span-8" aria-label="Selected case details">
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div>
                    <h2 className="font-serif text-2xl font-bold text-navy-900">{selected.id}</h2>
                    <p className="text-slate-600">
                      vs. {selected.respondent_advocate || "Demo Advocate"} · {selected.respondent_firm || "Demo & Associates"}
                    </p>
                  </div>
                  <Badge variant={(STATE_VARIANT[selected.state] || "submitted") as any}>{STATE_LABELS[selected.state] || selected.state}</Badge>
                </div>

                {detail && (
                  <div className="grid gap-4 lg:grid-cols-3">
                    <Card className="lg:col-span-2">
                      <h2 className="font-bold text-navy-900 mb-4">Complaint</h2>
                      <dl className="space-y-3 text-sm">
                        <div><dt className="text-slate-500">Grounds</dt><dd className="text-navy-900">{(selected.grounds || []).length > 0 ? (selected.grounds as string[]).map((g) => g.replace(/_/g, " ").toLowerCase()).join(", ") : "—"}</dd></div>
                        <div><dt className="text-slate-500">State</dt><dd className="text-navy-900">{detail.state}</dd></div>
                        <div><dt className="text-slate-500">Human guards</dt><dd className="text-navy-900 text-sm">{(detail.flags || []).length > 0 ? (detail.flags as string[]).map((f) => f.replace(/_/g, " ").toLowerCase()).join(", ") : "None recorded"}</dd></div>
                      </dl>
                    </Card>

                    <Card>
                      <h2 className="font-bold text-navy-900 mb-4">Ledger</h2>
                      {ledger ? (
                        <div className="space-y-4">
                          <div className="flex items-baseline gap-2"><span className="text-3xl font-bold text-navy-900">KSh {Number(ledger.received).toLocaleString()}</span><span className="text-sm text-slate-500">received</span></div>
                          <div className="flex items-baseline gap-2"><span className="text-3xl font-bold text-navy-900">KSh {Number(ledger.accounted).toLocaleString()}</span><span className="text-sm text-slate-500">accounted</span></div>
                          <div className="flex items-baseline gap-2"><span className={`text-3xl font-bold ${gap > 0 ? "text-amber-700" : "text-green-600"}`}>KSh {gap.toLocaleString()}</span><span className="text-sm text-slate-500">unaccounted gap</span></div>
                          {ledger.needs_human_review && (<div className="bg-amber-50 border border-amber-200 rounded-lg p-3"><p className="text-amber-800 text-xs font-medium">⚠ Some figures need human review before totals are final.</p></div>)}
                          {ledger.pending_review && ledger.pending_review.length > 0 && (<div className="bg-slate-50 border border-slate-200 rounded-lg p-3"><p className="text-slate-700 text-xs font-medium mb-2">Pending review:</p><ul className="text-xs text-slate-600 space-y-1">{ledger.pending_review.map((p, i) => (<li key={i}>{p.source_evidence_id} · KSh {Number(p.amount).toLocaleString()}</li>))}</ul></div>)}
                        </div>
                      ) : (<p className="text-slate-600 text-sm">No ledger entries.</p>)}
                    </Card>

                    <Card className="lg:col-span-3">
                      <div className="flex items-center justify-between mb-4">
                        <h2 className="font-bold text-navy-900">Evidence on file</h2>
                        <Button variant="secondary" size="sm" aria-label="add another document"><Download size={14} className="mr-1" /> Add document</Button>
                      </div>
                      <div className="space-y-3">
                        {evidence.length > 0 ? (
                          evidence.map((item) => (
                            <div key={item.id} className="flex items-center justify-between p-3 border border-slate-200 rounded-lg bg-white">
                              <div className="flex items-center gap-3">
                                <Shield size={16} className="text-slate-400" />
                                <div><div className="text-sm font-medium text-navy-900">{item.filename}</div><div className="text-xs text-slate-500">{Math.round(item.size / 1024)} KB · {item.uploaded_at.slice(0, 10)}</div></div>
                              </div>
                              <Button size="sm" onClick={() => handleVerifyEvidence(item.id)} aria-label={`Verify integrity for ${item.filename}`}><Eye size={14} className="mr-1" /> Verify integrity</Button>
                            </div>
                          ))
                        ) : (<p className="text-slate-600 text-sm text-center py-4">No evidence on file.</p>)}
                      </div>
                    </Card>
                  </div>
                )}
                {detail && detail.audit && detail.audit.length > 0 && (
                  <Card>
                    <h2 className="font-bold text-navy-900 mb-4">Audit trail</h2>
                    <div className="space-y-4 relative pl-8">
                      <div className="absolute left-0 top-0 w-0.5 h-full bg-slate-200" />
                      {detail.audit.map((entry, i) => (
                        <div key={i} className="relative mb-4 last:mb-0">
                          <div className="flex items-center gap-3 mb-1">
                            <div className="w-5 h-5 rounded-full border flex items-center justify-center text-[10px] font-bold z-10 bg-white border-teal-200 text-teal-600">{i + 1}</div>
                            <span className="text-xs text-slate-600">{String(entry.at)}</span>
                          </div>
                          <h4 className="font-bold text-navy-900 text-sm">{String(entry.action)}</h4>
                          <p className="text-xs text-slate-500">{String(entry.from)} → {String(entry.to)} · {String(entry.actor_id)} ({String(entry.actor_role)})</p>
                        </div>
                      ))}
                    </div>
                  </Card>
                )}
              </section>
            )}
          </div>
        )}
      </section>

      {syncOpen && (
        <div className="fixed inset-0 z-50 flex flex-col" role="dialog" aria-modal="true" aria-label="mock agency sync" onKeyDown={handleKeyDown}>
          <div className="absolute inset-0 bg-black/40 backdrop-blur-sm" onClick={() => setSyncOpen(false)} />
          <div className="flex-1 flex flex-col h-full w-full max-w-md ml-auto shadow-xl border-l border-slate-200 bg-white">
            <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 bg-slate-50">
              <h2 className="font-bold text-navy-900">Mock agency sync</h2>
              <Button ref={closeRef} variant="ghost" size="sm" onClick={() => setSyncOpen(false)} aria-label="close sync drawer">Close sync drawer</Button>
            </div>
            <div className="flex-1 overflow-y-auto p-6">
              <p className="text-sm text-slate-600 mb-4">Emitted events for{selected ? ` case ${selected.id}` : " all cases"}:</p>
              {events.length > 0 ? (
                <div className="space-y-3">{events.map((ev) => (
                  <div key={ev.id} className="p-3 border border-slate-200 rounded-lg bg-slate-50 text-sm">
                    <div className="flex justify-between mb-1"><span className="font-medium text-navy-900">{ev.adapter}</span><span className="text-slate-400">{ev.created_at.slice(0, 16)}</span></div>
                    <div className="text-slate-600">{ev.event_type}</div>
                  </div>
                ))}</div>
              ) : (<p className="text-slate-500 text-sm text-center py-4">No events yet. Use the emit buttons below.</p>)}
              <div className="space-y-2 pt-6">{["ecitizen", "oag", "lsk", "judiciary"].map((adapter) => (
                <Button key={adapter} onClick={() => handleSync(adapter, "case_opened")} variant="ghost" className="w-full justify-start text-sm">Emit to {adapter.charAt(0).toUpperCase() + adapter.slice(1)}</Button>
              ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}