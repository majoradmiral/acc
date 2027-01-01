import * as React from "react";
import { Card } from "@/components/ui/card";

const grounds = [
  {
    code: "MISAPPROPRIATION_OR_NON_ACCOUNTING_OF_CLIENT_FUNDS",
    title: "Client funds or property not accounted for",
    description: "Client money is missing, mixed, or not remitted on request.",
    required_documents: ["Fee agreement", "Bank statements"],
  },
  {
    code: "FEES",
    title: "Unfair or excessive fees",
    description: "Advocate charged fees without a signed fee agreement or itemized note.",
    required_documents: ["Fee agreement", "Invoice"],
  },
  {
    code: "NEGLIGENCE",
    title: "Negligence",
    description: "Advocate failed to act with reasonable care and skill.",
    required_documents: ["Retainer letter", "Correspondence"],
  },
  {
    code: "FILE_RELEASE",
    title: "Failure to release client file",
    description: "Advocate has not released the client file after repeated requests.",
    required_documents: ["File release request", "Correspondence"],
  },
];

export function GroundsGuidance() {
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-navy-900">
        Grounds of misconduct and required documents
      </h1>
      <p className="text-slate-600">
        Select a ground to see the typical required documents and remedy.
      </p>
      <div className="space-y-4">
        {grounds.map((g) => (
          <Card key={g.code}>
            <h2 className="font-bold text-navy-900 text-lg mb-2">{g.title}</h2>
            <p className="text-slate-600 text-sm mb-3">{g.description}</p>
            <dl className="space-y-2 text-sm">
              <div className="flex">
                <dt className="text-slate-500 w-40">Required documents:</dt>
                <dd className="text-navy-900">
                  {g.required_documents.join(", ")}
                </dd>
              </div>
            </dl>
          </Card>
        ))}
      </div>
    </div>
  );
}