import { Link } from "react-router-dom";
import { Bell } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { DemoOnlyNotice } from "@/components/demo-only-notice";
import {
  demoComplaints,
  formatDemoDate,
  type DemoComplaint,
  type DemoNotice,
} from "@/lib/demo-complaints";

export function Notices() {
  const notices = demoComplaints.filter(
    (complaint): complaint is DemoComplaint & { notice: DemoNotice } =>
      complaint.notice !== null,
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">Sample notices</h1>
        <p className="text-slate-600">
          Notice service and response status examples, without response content.
        </p>
      </div>

      <DemoOnlyNotice />

      <div className="space-y-4">
        {notices.map((complaint) => (
          <Card key={complaint.id}>
            <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
              <div>
                <h2 className="font-bold text-navy-900">
                  Sample case {complaint.id}
                </h2>
                <p className="text-sm text-slate-600">
                  Respondent: {complaint.respondent}
                </p>
              </div>
              <Badge variant={complaint.badgeVariant}>{complaint.notice.status}</Badge>
            </div>
            <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-slate-500">Sample service date</dt>
                <dd className="text-slate-800">
                  {formatDemoDate(complaint.notice.servedAt)}
                </dd>
              </div>
              <div>
                <dt className="text-slate-500">Sample response deadline</dt>
                <dd className="text-slate-800">
                  {formatDemoDate(complaint.notice.dueAt)}
                </dd>
              </div>
            </dl>
            <p className="mt-3 text-xs text-slate-500">
              The advocate&rsquo;s response details are not shown.
            </p>
            <Link
              to={`/complaints/${complaint.id}`}
              className="mt-4 inline-flex items-center gap-2 text-sm text-teal-700 hover:underline"
            >
              <Bell size={14} aria-hidden="true" />
              View sample case status
            </Link>
          </Card>
        ))}
      </div>
    </div>
  );
}
