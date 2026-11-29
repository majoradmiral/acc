import * as React from "react";
import { Link, useNavigate } from "react-router-dom";
import { FileText, Clock, ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

const complaints = [
  {
    id: "C-20261129-AB12CD",
    advocate: "Mwangi & Co. Advocates",
    filed: "10 Nov 2026",
    status: "notice-issued",
    statusLabel: "Notice issued",
  },
  {
    id: "C-20261015-EF34GH",
    advocate: "Kamau & Associates",
    filed: "15 Oct 2026",
    status: "decided",
    statusLabel: "Decided",
  },
  {
    id: "C-20260902-IJ56KL",
    advocate: "Odhiambo Chambers",
    filed: "02 Sep 2026",
    status: "under-review",
    statusLabel: "Under review",
  },
];

export function ComplaintsList() {
  const navigate = useNavigate();

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">My complaints</h1>
          <p className="text-slate-600">
            Track the status of every complaint you have filed.
          </p>
        </div>
        <Link to="/complaints/new">
          <Button variant="default">
            <ArrowRight size={16} className="mr-2" />
            File new complaint
          </Button>
        </Link>
      </div>

      <div className="space-y-4">
        {complaints.map((complaint) => (
          <Card
            key={complaint.id}
            className="cursor-pointer hover:border-teal-200 transition-border"
            onClick={() => navigate(`/complaints/${complaint.id}`)}
          >
            <div className="flex justify-between items-start">
              <div>
                <h3 className="font-bold text-navy-900">{complaint.id}</h3>
                <p className="text-slate-600 text-sm">
                  {complaint.advocate}
                </p>
                <p className="text-xs text-slate-400 mt-1">
                  Filed {complaint.filed}
                </p>
              </div>
              <Badge variant={complaint.status as any}>
                {complaint.statusLabel}
              </Badge>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}