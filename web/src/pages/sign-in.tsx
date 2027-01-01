import * as React from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Card } from "@/components/ui/card";
import {
  createDemoSession,
  DEMO_ROLE_KEY,
  DEMO_TOKEN_KEY,
} from "@/lib/api";

const DEMO_ROLES = [
  { value: "COMPLAINANT", label: "Complainant" },
  { value: "REGISTRY", label: "Registry" },
  { value: "INVESTIGATOR", label: "Investigator" },
  { value: "ADR_OFFICER", label: "ADR officer" },
  { value: "PROSECUTOR", label: "Prosecutor" },
  { value: "TRIBUNAL", label: "Tribunal" },
  { value: "ENFORCEMENT", label: "Enforcement" },
  { value: "SUPERADMIN", label: "Superadmin" },
];

export function SignIn() {
  const navigate = useNavigate();
  const [role, setRole] = React.useState("INVESTIGATOR");
  const [error, setError] = React.useState<string | null>(null);
  const [submitting, setSubmitting] = React.useState(false);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const session = await createDemoSession(role);
      window.sessionStorage.setItem(DEMO_TOKEN_KEY, session.access_token);
      window.sessionStorage.setItem(DEMO_ROLE_KEY, session.actor.role);
      navigate(
        role === "COMPLAINANT"
          ? "/dashboard"
          : role === "REGISTRY"
            ? "/staff"
            : "/staff/workbench",
      );
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to start a demo session");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-slate-50">
      <div className="w-full max-w-md p-6">
        <Card className="mx-auto">
          <div className="flex flex-col items-center gap-4 mb-8">
            <span className="text-teal-600">⚖</span>
            <span className="font-serif text-2xl font-bold text-navy-900">Complaints Portal</span>
            <h2 className="text-xl font-bold text-navy-900">Demo identity</h2>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div className="space-y-2">
              <Label htmlFor="demo-role">Choose a simulated role</Label>
              <select
                id="demo-role"
                value={role}
                onChange={(event) => setRole(event.target.value)}
                className="input"
              >
                {DEMO_ROLES.map((item) => (
                  <option key={item.value} value={item.value}>{item.label}</option>
                ))}
              </select>
              <p className="text-xs text-slate-500">
                Anyone using this local demo can select any role. This does not verify identity.
              </p>
            </div>

            <div className="flex items-center justify-between">
              <Link to="/" className="text-sm text-teal-600 hover:underline">
                Back to portal
              </Link>
            </div>

            {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
            <Button type="submit" className="w-full" disabled={submitting}>
              {submitting ? "Starting demo…" : "Continue as this demo role"}
            </Button>
          </form>

          <p className="mt-6 text-center text-xs text-slate-500">
            Simulation only — never use this identity selector with real case data.
          </p>
        </Card>
      </div>

      <footer className="mt-auto border-t border-slate-200 bg-slate-50 py-4">
        <div className="container text-center text-sm text-slate-500">
          <p>Prototype byVerityCore — not an official government site. Demonstration only.</p>
        </div>
      </footer>
    </div>
  );
}