import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Bell, CheckCircle2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { DemoOnlyNotice } from "@/components/demo-only-notice";
import { formatDemoDate, getDemoComplaint } from "@/lib/demo-complaints";

export function ComplaintDetail() {
  const { caseId } = useParams<{ caseId: string }>();
  const complaint = getDemoComplaint(caseId);

  if (!complaint) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-bold text-navy-900">Sample complaint not found</h1>
        <p className="text-slate-600">
          This demo page only contains synthetic sample cases.
        </p>
        <Link to="/complaints" className="text-teal-700 hover:underline">
          <ArrowLeft size={16} className="mr-1 inline" aria-hidden="true" />
          Back to sample complaints
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">
            Sample case {complaint.id}
          </h1>
          <p className="text-slate-600">Respondent: {complaint.respondent}</p>
        </div>
        <Badge variant={complaint.badgeVariant}>{complaint.statusLabel}</Badge>
      </div>

      <DemoOnlyNotice />

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <h2 className="font-bold text-navy-900">Sample case milestones</h2>
          <ol className="mt-5 space-y-4">
            {complaint.timeline.map((event) => (
              <li key={event.id} className="flex items-start gap-3">
                <CheckCircle2
                  className="mt-0.5 shrink-0 text-green-700"
                  size={18}
                  aria-hidden="true"
                />
                <div>
                  <p className="text-sm font-medium text-slate-800">{event.title}</p>
                  <p className="text-xs text-slate-500">
                    Sample date: {formatDemoDate(event.date)}
                  </p>
                </div>
              </li>
            ))}
          </ol>
        </Card>

        <div className="space-y-6">
          <Card>
            <div className="flex items-start gap-3">
              <Bell className="mt-0.5 shrink-0 text-slate-600" size={18} aria-hidden="true" />
              <div>
                <h2 className="font-bold text-navy-900">Sample notice status</h2>
                {complaint.notice ? (
                  <>
                    <p className="mt-2 text-sm text-slate-700">{complaint.notice.status}</p>
                    <dl className="mt-3 space-y-2 text-sm text-slate-600">
                      <div>
                        <dt className="text-slate-500">Sample service date</dt>
                        <dd>{formatDemoDate(complaint.notice.servedAt)}</dd>
                      </div>
                      <div>
                        <dt className="text-slate-500">Sample response deadline</dt>
                        <dd>{formatDemoDate(complaint.notice.dueAt)}</dd>
                      </div>
                    </dl>
                    <p className="mt-3 text-xs text-slate-500">
                      The advocate&rsquo;s response content and documents are not displayed.
                    </p>
                  </>
                ) : (
                  <p className="mt-2 text-sm text-slate-600">
                    No notice is recorded for this sample case.
                  </p>
                )}
              </div>
            </div>
          </Card>

          <Card>
            <h2 className="font-bold text-navy-900">About this view</h2>
            <p className="mt-2 text-sm text-slate-600">
              This example shows status only. It does not assess the complaint or
              predict an outcome.
            </p>
          </Card>
        </div>
      </div>

      <Link to="/complaints" className="text-sm text-teal-700 hover:underline">
        <ArrowLeft size={16} className="mr-1 inline" aria-hidden="true" />
        Back to sample complaints
      </Link>
    </div>
  );
}
