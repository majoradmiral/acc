import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { DemoOnlyNotice } from "@/components/demo-only-notice";
import { demoComplaints, formatDemoDate } from "@/lib/demo-complaints";

export function ComplaintsList() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">Sample complaints</h1>
        <p className="text-slate-600">
          Examples of how case status may be presented to a complainant.
        </p>
      </div>

      <DemoOnlyNotice />

      <div className="space-y-4">
        {demoComplaints.map((complaint) => (
          <Link
            key={complaint.id}
            to={`/complaints/${complaint.id}`}
            className="block rounded-lg focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-700"
          >
            <Card className="transition-colors hover:border-teal-300">
              <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                <div>
                  <h2 className="font-bold text-navy-900">{complaint.id}</h2>
                  <p className="text-sm text-slate-600">
                    Respondent: {complaint.respondent}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    Sample filing date: {formatDemoDate(complaint.filedAt)}
                  </p>
                </div>
                <Badge variant={complaint.badgeVariant}>{complaint.statusLabel}</Badge>
              </div>
              {complaint.notice && (
                <p className="mt-3 text-sm text-slate-600">
                  Sample notice: {complaint.notice.status}
                </p>
              )}
            </Card>
          </Link>
        ))}
      </div>

      <Link to="/complaints/new">
        <Button variant="secondary">
          File a complaint <ArrowRight size={16} className="ml-2" />
        </Button>
      </Link>
    </div>
  );
}
