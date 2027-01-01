import { Link } from "react-router-dom";
import { ArrowRight, Bell, Check, Clock3, FilePlus2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { DemoOnlyNotice } from "@/components/demo-only-notice";
import { demoComplaints, formatDemoDate } from "@/lib/demo-complaints";

export function Dashboard() {
  const complaint = demoComplaints[0];

  return (
    <main id="main" className="mx-auto w-full max-w-6xl space-y-7 py-4 sm:py-8">
      <header className="flex flex-col gap-5 rounded-3xl bg-white p-6 shadow-sm ring-1 ring-slate-200 sm:p-8 md:flex-row md:items-end md:justify-between">
        <div className="max-w-2xl">
          <p className="eyebrow">Applicant portal · sample workspace</p>
          <h1 className="mt-2 font-serif text-3xl font-bold text-navy-900 sm:text-4xl">
            Your complaint journey
          </h1>
          <p className="mb-0 mt-3 max-w-xl leading-7 text-slate-600">
            A simple view of recorded milestones and the next date in this
            demonstration case.
          </p>
        </div>
        <Link to="/complaints/new" className="btn btn--primary w-full justify-center md:w-auto">
          <FilePlus2 size={18} aria-hidden="true" />
          Start a complaint preview
        </Link>
      </header>

      <DemoOnlyNotice />

      <section aria-label="Sample case summary" className="grid gap-4 sm:grid-cols-3">
        <article className="portal-metric">
          <p className="eyebrow">Tracking reference</p>
          <p className="mt-3 break-all font-mono text-lg font-bold text-navy-900">
            {complaint.id}
          </p>
          <p className="mb-0 mt-2 text-sm text-slate-600">Sample reference only</p>
        </article>
        <article className="portal-metric">
          <p className="eyebrow">Current stage</p>
          <div className="mt-3">
            <Badge variant={complaint.badgeVariant}>{complaint.statusLabel}</Badge>
          </div>
          <p className="mb-0 mt-3 text-sm text-slate-600">
            Respondent: {complaint.respondent}
          </p>
        </article>
        <article className="portal-metric">
          <p className="eyebrow">Sample filing date</p>
          <p className="mt-3 text-xl font-bold text-navy-900">
            {formatDemoDate(complaint.filedAt)}
          </p>
          <p className="mb-0 mt-2 text-sm text-slate-600">
            Dates shown are examples, not live case updates.
          </p>
        </article>
      </section>

      <div className="grid gap-5 lg:grid-cols-5">
        <section
          className="portal-panel lg:col-span-3"
          aria-labelledby="sample-progress-heading"
        >
          <div className="mb-6">
            <p className="eyebrow">Case activity</p>
            <h2 id="sample-progress-heading" className="mt-2 font-serif text-2xl font-bold text-navy-900">
              What has happened
            </h2>
          </div>
          <ol className="space-y-0">
            {complaint.timeline.map((event, index) => (
              <li key={event.id} className="relative flex gap-4 pb-6 last:pb-0">
                {index < complaint.timeline.length - 1 && (
                  <span
                    aria-hidden="true"
                    className="absolute left-[15px] top-8 h-[calc(100%-1rem)] w-px bg-emerald-200"
                  />
                )}
                <span className="relative z-10 grid h-8 w-8 shrink-0 place-items-center rounded-full bg-emerald-100 text-emerald-900 ring-4 ring-white">
                  <Check size={16} aria-hidden="true" />
                </span>
                <div className="min-w-0 flex-1 border-b border-slate-100 pb-5 last:border-0 last:pb-0">
                  <p className="mb-1 font-semibold text-navy-900">{event.title}</p>
                  <p className="mb-0 text-sm text-slate-600">
                    Sample date: {formatDemoDate(event.date)}
                  </p>
                </div>
              </li>
            ))}
          </ol>
        </section>

        <aside className="portal-panel lg:col-span-2" aria-labelledby="sample-notice-heading">
          <div className="mb-5 flex h-11 w-11 items-center justify-center rounded-xl bg-amber-50 text-amber-900">
            <Bell size={20} aria-hidden="true" />
          </div>
          <p className="eyebrow">Reply status · sample</p>
          <h2 id="sample-notice-heading" className="mt-2 font-serif text-xl font-bold text-navy-900">
            {complaint.notice?.status ?? "No sample notice"}
          </h2>
          {complaint.notice && (
            <dl className="mt-5 space-y-4">
              <div>
                <dt className="text-sm text-slate-600">Sample service date</dt>
                <dd className="mt-1 font-semibold text-navy-900">
                  {formatDemoDate(complaint.notice.servedAt)}
                </dd>
              </div>
              <div className="rounded-xl bg-amber-50 p-4">
                <dt className="flex items-center gap-2 text-sm font-semibold text-amber-950">
                  <Clock3 size={16} aria-hidden="true" />
                  Sample response deadline
                </dt>
                <dd className="mt-1 font-bold text-amber-950">
                  {formatDemoDate(complaint.notice.dueAt)}
                </dd>
              </div>
            </dl>
          )}
          <p className="mb-0 mt-5 text-sm leading-6 text-slate-600">
            Response details are not shown in this complainant-facing example.
          </p>
        </aside>
      </div>

      <nav aria-label="Sample case actions" className="flex flex-wrap gap-3">
        <Link to={`/complaints/${complaint.id}`} className="btn btn--secondary">
          View sample case <ArrowRight size={17} aria-hidden="true" />
        </Link>
        <Link to="/notices" className="btn btn--secondary">
          View sample notices
        </Link>
      </nav>
    </main>
  );
}
