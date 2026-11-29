import * as React from "react";
import { useNavigate } from "react-router-dom";
import {
  Clock,
  FileText,
  Shield,
  Bell,
  CheckCircle2,
  AlertCircle,
  ArrowRight,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";

const trackerSteps = [
  { id: "submitted", label: "Submitted", status: "completed" as const },
  { id: "registered", label: "Registered", status: "completed" as const },
  { id: "notice", label: "Notice issued", status: "current" as const },
  { id: "investigation", label: "Under investigation", status: "pending" as const },
  { id: "decided", label: "Decided", status: "pending" as const },
];

export function Dashboard() {
  const navigate = useNavigate();

  const summaryCards = [
    { label: "Active cases", value: "1", color: "blue" },
    { label: "Unread notices", value: "0", color: "slate" },
    { label: "Closed cases", value: "0", color: "green" },
  ];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">Dashboard</h1>
        <p className="text-slate-600">
          Track your active case and see what needs your attention.
        </p>
      </div>

      <div className="grid md:grid-cols-3 gap-6">
        {summaryCards.map((card, i) => (
          <Card key={i}>
            <h3 className="text-sm font-medium text-slate-500">{card.label}</h3>
            <div className="mt-2 flex items-baseline gap-1">
              <span className="text-2xl font-bold text-navy-900">{card.value}</span>
            </div>
          </Card>
        ))}
      </div>

      <div className="bg-white border border-slate-200 rounded-lg p-6">
        <h2 className="text-lg font-bold text-navy-900 mb-4">Your active case</h2>
        <div className="flex items-center justify-between mb-6">
          <div>
            <h3 className="font-bold text-navy-900">C-20261129-AB12CD</h3>
            <p className="text-sm text-slate-500">
              vs. Mwangi & Co. Advocates · Client funds not accounted for
            </p>
          </div>
          <Badge variant="notice-issued">
            <Clock size={14} className="mr-2" /> Notice issued
          </Badge>
        </div>

        <div className="mb-6">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium text-slate-600">Progress</span>
            <span className="text-sm font-medium text-teal-600">40% complete</span>
          </div>
          <Progress value={40} />
        </div>

        <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 mb-6" role="status" aria-live="polite">
          <div className="flex items-start gap-3">
            <AlertCircle size={20} className="text-amber-600 mt-0.5" />
            <div>
              <h3 className="font-bold text-amber-800 text-sm">Action required: Advocate response</h3>
              <p className="text-amber-700 text-sm">
                The advocate&rsquo;s response to your notice is due by{" "}
                <span className="font-bold">29 November 2026</span>. If you do not hear
                back, the case may proceed to investigation.
              </p>
            </div>
          </div>
        </div>

        <div className="space-y-3">
          {trackerSteps.map((step) => (
            <div
              key={step.id}
              className="flex items-center gap-3 py-2"
            >
              <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold border">
                {step.status === "completed" && (
                  <span className="text-green-600 border-green-200 bg-green-50">
                    <CheckCircle2 size={12} />
                  </span>
                )}
                {step.status === "current" && (
                  <span className="text-teal-600 border-teal-200 bg-teal-50">
                    {trackerSteps.indexOf(step) + 1}
                  </span>
                )}
                {step.status === "pending" && (
                  <span className="text-slate-400 border-slate-200 bg-slate-50">
                    {trackerSteps.indexOf(step) + 1}
                  </span>
                )}
              </div>
              <span className={
                step.status === "completed" ? "text-slate-600"
                : step.status === "current" ? "text-teal-700 font-medium"
                : "text-slate-400"
              }>
                {step.label}
              </span>
            </div>
          ))}
        </div>
      </div>

      <div className="flex gap-4">
        <Button
          onClick={() => navigate("/complaints/new")}
          className="flex-1"
        >
          <ArrowRight size={16} className="mr-2" />
          File another complaint
        </Button>
        <Button variant="secondary" className="flex-1">
          View all complaints
        </Button>
      </div>
    </div>
  );
}