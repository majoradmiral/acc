import * as React from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import {
  FileText,
  Clock,
  Shield,
  CheckCircle2,
  Calendar,
  ArrowRight,
  Lock,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";

const timelineEvents = [
  {
    date: "10 Nov 2026",
    title: "Complaint submitted",
    description: "Filed against Mwangi & Co. Advocates — client funds not accounted for.",
    status: "completed" as const,
  },
  {
    date: "12 Nov 2026",
    title: "Case registered",
    description: "Registry confirmed jurisdiction and registered the case.",
    status: "completed" as const,
  },
  {
    date: "15 Nov 2026",
    title: "Notice issued",
    description: "Notice sent to advocate. Response due within 14 days.",
    status: "current" as const,
  },
  {
    date: "29 Nov 2026",
    title: "Advocate response due",
    description: "Deadline for the advocate to file a reply to the notice.",
    status: "pending" as const,
  },
];

const evidenceItems = [
  {
    id: "EV-001",
    filename: "fee-agreement.pdf",
    size: "245 KB",
    uploaded: "10 Nov 2026",
    hash: "a3f5c82e...9b1d4f",
    verified: true,
  },
  {
    id: "EV-002",
    filename: "bank-statement.jpg",
    size: "1.2 MB",
    uploaded: "10 Nov 2026",
    hash: "7e1a9b3c...4f2e8a",
    verified: false,
  },
];

export function ComplaintDetail() {
  const { caseId } = useParams<{ caseId: string }>();
  const navigate = useNavigate();

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">
            Case {caseId}
          </h1>
          <p className="text-slate-600">
            vs. Mwangi & Co. Advocates · Client funds not accounted for
          </p>
        </div>
        <Badge variant="notice-issued">
          <Clock size={14} className="mr-2" /> Notice issued
        </Badge>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <Card>
            <div className="flex items-center justify-between mb-6">
              <h2 className="font-bold text-navy-900">Case timeline</h2>
              <Link to="/complaints" className="text-sm text-teal-600 hover:underline">
                ← Back to all complaints
              </Link>
            </div>
            <div className="space-y-6 relative pl-8">
              <div className="absolute left-0 top-3 w-0.5 h-full bg-slate-200" />
              {timelineEvents.map((event, i) => (
                <div key={i} className="relative mb-4 last:mb-0">
                  <div className="flex items-center gap-3 mb-1">
                    <div className="w-6 h-6 rounded-full border flex items-center justify-center text-xs font-bold z-10 bg-white">
                      {event.status === "completed" && (
                        <span className="text-green-600 border-green-200 bg-green-50">
                          <CheckCircle2 size={10} />
                        </span>
                      )}
                      {event.status === "current" && (
                        <span className="text-teal-600 border-teal-200 bg-teal-50">
                          <Calendar size={10} />
                        </span>
                      )}
                      {event.status === "pending" && (
                        <span className="text-slate-400 border-slate-200 bg-slate-50">
                          {i + 1}
                        </span>
                      )}
                    </div>
                    <span className="text-sm font-medium text-slate-600">
                      {event.date}
                    </span>
                  </div>
                  <h4 className="font-bold text-navy-900 text-sm">{event.title}</h4>
                  <p className="text-sm text-slate-500">{event.description}</p>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-navy-900">Evidence on file</h2>
              <Button variant="secondary" size="sm" onClick={() => navigate("/evidence")}>
                Add evidence
              </Button>
            </div>
            <div className="space-y-4">
              {evidenceItems.map((item) => (
                <div key={item.id} className="flex items-center justify-between p-4 border border-slate-200 rounded-lg">
                  <div className="flex items-center gap-3">
                    <Shield size={18} className="text-slate-400" />
                    <div>
                      <div className="text-sm font-medium text-navy-900">{item.filename}</div>
                      <div className="text-xs text-slate-500">
                        {item.size} · Uploaded {item.uploaded}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className="flex items-center gap-1 text-xs">
                      <span className="font-mono text-slate-400">{item.hash}</span>
                    </div>
                    <Badge variant={item.verified ? "verified" : "action-required"}>
                      {item.verified ? "Integrity verified" : "Verify integrity"}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <h2 className="font-bold text-navy-900 mb-4">What happens next</h2>
            <ol className="space-y-3 text-sm text-slate-600 list-decimal list-inside">
              <li>The advocate has 14 days to respond to the notice.</li>
              <li>An ACC officer reviews the response and evidence.</li>
              <li>You will be notified if more information is needed.</li>
              <li>ACC decides whether to close, settle, or proceed.</li>
            </ol>
          </Card>

          <Card>
            <h2 className="font-bold text-navy-900 mb-4">Case details</h2>
            <dl className="space-y-3 text-sm">
              <div>
                <dt className="text-slate-500">Reference</dt>
                <dd className="font-medium text-navy-900">{caseId}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Filed</dt>
                <dd className="font-medium text-navy-900">10 Nov 2026</dd>
              </div>
              <div>
                <dt className="text-slate-500">Category</dt>
                <dd className="font-medium text-navy-900">Client funds not accounted for</dd>
              </div>
            </dl>
          </Card>

          <Card className="bg-slate-50 border-slate-200">
            <div className="flex items-start gap-3">
              <Lock size={18} className="text-slate-500 mt-0.5" />
              <div>
                <h2 className="font-bold text-navy-900 mb-1">Need help?</h2>
                <p className="text-sm text-slate-600 mb-3">
                  This is a prototype view. For real complaints, confirm contact details with ACC.
                </p>
                <Link to="/complaints" className="inline-flex items-center gap-1 text-sm text-teal-600 hover:underline">
                  View all complaints <ArrowRight size={14} />
                </Link>
              </div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
