import * as React from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  acceptCaseHandoff,
  Division,
  fetchManagementQueues,
  ManagementQueues as ManagementQueuesData,
  rejectCaseHandoff,
  requestCaseHandoff,
} from "@/lib/api";

const DIVISIONS: Division[] = [
  "REGISTRY",
  "INVESTIGATOR",
  "ADR_OFFICER",
  "PROSECUTOR",
  "TRIBUNAL",
  "ENFORCEMENT",
];

const DIVISION_LABELS: Record<Division, string> = {
  REGISTRY: "Registry",
  INVESTIGATOR: "Review & Investigation",
  ADR_OFFICER: "IHADR",
  PROSECUTOR: "Prosecution",
  TRIBUNAL: "Tribunal",
  ENFORCEMENT: "Enforcement",
};

function messageFrom(reason: unknown, fallback: string): string {
  return reason instanceof Error ? reason.message : fallback;
}

export function ManagementQueues() {
  const [queues, setQueues] = React.useState<ManagementQueuesData | null>(null);
  const [role] = React.useState(
    window.sessionStorage.getItem("acc_demo_role") || "INVESTIGATOR",
  );
  const [loading, setLoading] = React.useState(true);
  const [busy, setBusy] = React.useState<string | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [notice, setNotice] = React.useState<string | null>(null);
  const [targetByCase, setTargetByCase] = React.useState<Record<string, Division>>({});
  const [reasonByCase, setReasonByCase] = React.useState<Record<string, string>>({});
  const [rejectionByHandoff, setRejectionByHandoff] = React.useState<Record<number, string>>({});
  const metrics = queues
    ? [
        {
          label: "Cases in divisions",
          value: queues.queues.reduce((total, queue) => total + queue.case_count, 0),
        },
        {
          label: "Overdue",
          value: queues.queues.reduce((total, queue) => total + queue.overdue_count, 0),
        },
        {
          label: "Pending handoffs",
          value: queues.queues.reduce(
            (total, queue) => total + queue.pending_handoff_count,
            0,
          ),
        },
        ...(role === "SUPERADMIN"
          ? [{ label: "Awaiting assignment", value: queues.unassigned.length }]
          : []),
      ]
    : [];

  const refresh = React.useCallback(async () => {
    const result = await fetchManagementQueues();
    setQueues(result);
  }, []);

  React.useEffect(() => {
    let active = true;
    fetchManagementQueues()
      .then((result) => {
        if (active) setQueues(result);
      })
      .catch((reason: unknown) => {
        if (active) setError(messageFrom(reason, "Unable to load division queues"));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const runAction = async (
    key: string,
    action: () => Promise<unknown>,
    successMessage: string,
  ) => {
    setBusy(key);
    setError(null);
    setNotice(null);
    try {
      await action();
      await refresh();
      setNotice(successMessage);
    } catch (reason) {
      setError(messageFrom(reason, "Unable to complete handoff action"));
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="mx-auto max-w-7xl space-y-7">
      <header className="flex flex-col gap-4 border-b border-slate-200 pb-6 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="eyebrow">Case operations</p>
          <h1 className="mt-2 font-serif text-3xl font-bold text-navy-900">Division queues</h1>
          <p className="mb-0 mt-2 max-w-2xl text-sm leading-6 text-slate-600">
            Review ownership, deadlines, and requested handoffs. A case stays
            with its current division until the receiving officer accepts it.
          </p>
        </div>
        <span className="inline-flex w-fit items-center rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-900">
          Human decisions required
        </span>
      </header>

      {error && <p role="alert" className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-900">{error}</p>}
      {notice && <p role="status" className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">{notice}</p>}
      {loading && <p role="status" className="rounded-xl border border-slate-200 bg-white p-5 text-slate-600">Loading division queues…</p>}

      {!loading && queues && (
        <>
          <section aria-label="Queue summary" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            {metrics.map((metric) => (
              <article key={metric.label} aria-label={metric.label} className="portal-metric">
                <p className="eyebrow">{metric.label}</p>
                <p className="mb-0 mt-3 font-serif text-3xl font-bold text-navy-900">
                  {metric.value}
                </p>
              </article>
            ))}
          </section>

          <section aria-label="Division case queues" className="grid gap-4 xl:grid-cols-2">
          {queues.queues.map((queue) => (
            <Card key={queue.division} className="space-y-4">
              <header className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="eyebrow">Division</p>
                  <h2 className="mt-1 font-serif text-xl font-bold text-navy-900">
                  {DIVISION_LABELS[queue.division]}
                  </h2>
                </div>
                <div className="flex flex-wrap gap-2 text-xs font-semibold">
                  <span className="rounded-full bg-slate-100 px-3 py-1 text-slate-700">
                    {queue.case_count} cases
                  </span>
                  <span className={`rounded-full px-3 py-1 ${queue.overdue_count > 0 ? "bg-red-50 text-red-900" : "bg-emerald-50 text-emerald-900"}`}>
                    {queue.overdue_count} overdue
                  </span>
                  <span className="rounded-full bg-amber-50 px-3 py-1 text-amber-950">
                    {queue.pending_handoff_count} handoffs
                  </span>
                </div>
              </header>

              {queue.cases.map((item) => (
                <article
                  key={item.case_id}
                  className="space-y-3 rounded border border-slate-200 p-4"
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <h3 className="font-semibold text-navy-900">{item.case_id}</h3>
                      <p className="text-sm text-slate-600">
                        {item.state} · Held by {item.officer || "unassigned officer"}
                      </p>
                    </div>
                    {item.overdue ? (
                      <p className="text-sm font-medium text-red-700">
                        Overdue: {item.overdue_deadlines.join(", ")}
                      </p>
                    ) : (
                      <p className="text-sm text-green-800">No overdue deadlines</p>
                    )}
                  </div>

                  {item.can_request_handoff && (
                    <div className="grid gap-3 border-t border-slate-200 pt-3 md:grid-cols-2">
                      <label className="space-y-1 text-sm">
                        <span>Receiving division for {item.case_id}</span>
                        <select
                          className="input"
                          aria-label={`Receiving division for ${item.case_id}`}
                          value={
                            targetByCase[item.case_id]
                            ?? DIVISIONS.find((division) => division !== queue.division)
                          }
                          onChange={(event) => setTargetByCase((previous) => ({
                            ...previous,
                            [item.case_id]: event.target.value as Division,
                          }))}
                        >
                          {DIVISIONS.filter((division) => division !== queue.division).map((division) => (
                            <option key={division} value={division}>
                              {DIVISION_LABELS[division]}
                            </option>
                          ))}
                        </select>
                      </label>
                      <label className="space-y-1 text-sm">
                        <span>Handoff reason for {item.case_id}</span>
                        <textarea
                          className="input min-h-10"
                          aria-label={`Handoff reason for ${item.case_id}`}
                          value={reasonByCase[item.case_id] ?? ""}
                          onChange={(event) => setReasonByCase((previous) => ({
                            ...previous,
                            [item.case_id]: event.target.value,
                          }))}
                        />
                      </label>
                      <div className="md:col-span-2">
                        <Button
                          disabled={
                            busy !== null
                            || !(reasonByCase[item.case_id] ?? "").trim()
                          }
                          onClick={() => void runAction(
                            item.case_id,
                            () => requestCaseHandoff(
                              item.case_id,
                              targetByCase[item.case_id]
                                ?? DIVISIONS.find((division) => division !== queue.division)!,
                              reasonByCase[item.case_id],
                            ),
                            "Handoff requested. The case remains with its current division until acceptance.",
                          )}
                        >
                          {busy === item.case_id ? "Requesting…" : "Request handoff"}
                        </Button>
                      </div>
                    </div>
                  )}
                </article>
              ))}

              {queue.cases.length === 0 && (
                <p className="rounded-lg bg-slate-50 p-4 text-sm text-slate-600">No cases currently assigned.</p>
              )}

              {queue.pending_handoffs.map((handoff) => (
                <article
                  key={handoff.id}
                  className="space-y-3 rounded border border-amber-200 bg-amber-50 p-4"
                >
                  <div>
                    <h3 className="font-semibold text-navy-900">
                      Incoming handoff · {handoff.case_id}
                    </h3>
                    <p className="text-sm text-slate-700">
                      {DIVISION_LABELS[handoff.from_division]} →{" "}
                      {DIVISION_LABELS[handoff.to_division]}
                    </p>
                    <p className="mt-1 text-sm text-slate-700">{handoff.reason}</p>
                  </div>
                  {handoff.can_decide && (
                    <div className="flex flex-wrap items-end gap-2">
                      <label className="min-w-64 flex-1 space-y-1 text-sm">
                        <span>Reason for rejecting handoff {handoff.id}</span>
                        <textarea
                          className="input min-h-10"
                          aria-label={`Reason for rejecting handoff ${handoff.id}`}
                          value={rejectionByHandoff[handoff.id] ?? ""}
                          onChange={(event) => setRejectionByHandoff((previous) => ({
                            ...previous,
                            [handoff.id]: event.target.value,
                          }))}
                        />
                      </label>
                      <Button
                        disabled={busy !== null}
                        onClick={() => void runAction(
                          `accept-${handoff.id}`,
                          () => acceptCaseHandoff(handoff.case_id, handoff.id),
                          "Handoff accepted. The case is now held by this division.",
                        )}
                      >
                        {busy === `accept-${handoff.id}` ? "Accepting…" : "Accept handoff"}
                      </Button>
                      <Button
                        variant="secondary"
                        disabled={
                          busy !== null
                          || !(rejectionByHandoff[handoff.id] ?? "").trim()
                        }
                        onClick={() => void runAction(
                          `reject-${handoff.id}`,
                          () => rejectCaseHandoff(
                            handoff.case_id,
                            handoff.id,
                            rejectionByHandoff[handoff.id],
                          ),
                          "Handoff rejected. The case remains with its source division.",
                        )}
                      >
                        {busy === `reject-${handoff.id}` ? "Rejecting…" : "Reject handoff"}
                      </Button>
                    </div>
                  )}
                </article>
              ))}
              {queue.pending_handoffs.length === 0 && (
                <p className="text-sm text-slate-500">No pending incoming handoffs.</p>
              )}
            </Card>
          ))}
          </section>

          {role === "SUPERADMIN" && queues.unassigned.length > 0 && (
            <Card className="border-amber-200 bg-amber-50/50">
              <div className="flex flex-wrap items-end justify-between gap-3">
                <div>
                  <p className="eyebrow">Needs review</p>
                  <h2 className="mt-2 font-serif text-xl font-bold text-navy-900">Cases awaiting division assignment</h2>
                </div>
                <span className="rounded-full bg-amber-100 px-3 py-1 text-sm font-bold text-amber-950">
                  {queues.unassigned.length} unassigned
                </span>
              </div>
              <ul className="mt-4 grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
                {queues.unassigned.map((item) => (
                  <li key={item.case_id} className="rounded-lg border border-amber-200 bg-white p-3 text-sm">
                    <span className="block font-semibold text-navy-900">{item.case_id}</span>
                    <span className="mt-1 block text-slate-600">{item.state}</span>
                    {item.overdue && (
                      <span className="mt-2 block font-semibold text-red-800">
                        Overdue: {item.overdue_deadlines.join(", ")}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
