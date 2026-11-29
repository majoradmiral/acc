import * as React from "react";
import { Link, useNavigate } from "react-router-dom";
import { Mail, Lock, AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card } from "@/components/ui/card";

export function SignIn() {
  const navigate = useNavigate();
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    navigate("/dashboard");
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-slate-50">
      <div className="w-full max-w-md p-6">
        <Card className="mx-auto">
          <div className="flex flex-col items-center gap-4 mb-8">
            <span className="text-teal-600">⚖</span>
            <span className="font-serif text-2xl font-bold text-navy-900">Complaints Portal</span>
            <h2 className="text-xl font-bold text-navy-900">Staff sign in</h2>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div className="space-y-2">
              <Label htmlFor="email">Work email</Label>
              <Input
                id="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <Input
                  id="password"
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <button
                  type="button"
                  className="absolute inset-y-0 right-0 pr-3 text-slate-400 hover:text-slate-600"
                  aria-label="Toggle password visibility"
                >
                  <Lock size={18} />
                </button>
              </div>
              <p className="text-xs text-slate-500">
                Password managers and pasting are supported. No memory tests or puzzles.
              </p>
            </div>

            <div className="flex items-center justify-between">
              <label className="flex items-center gap-2 text-sm text-slate-600">
                <input type="checkbox" required /> I accept the terms of use
              </label>
              <Link to="/" className="text-sm text-teal-600 hover:underline">
                Back to portal
              </Link>
            </div>

            <Button type="submit" className="w-full">
              Sign in
            </Button>
          </form>

          <p className="mt-6 text-center text-xs text-slate-500">
            Demonstration only. No real credentials are stored or validated.
          </p>
        </Card>
      </div>

      <footer className="mt-auto border-t border-slate-200 bg-slate-50 py-4">
        <div className="container text-center text-sm text-slate-500">
          <p>Prototype — not an official government site. Demonstration only.</p>
        </div>
      </footer>
    </div>
  );
}