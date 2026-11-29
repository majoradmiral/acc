import * as React from "react";
import { Link } from "react-router-dom";
import { Shield, Mail, Phone, Clock, ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

const features = [
  {
    icon: Shield,
    title: "Safe to file",
    body: "Your complaint is hashed and timestamped when you submit it. Nothing can be altered without a record.",
  },
  {
    icon: Mail,
    title: "Get a reply",
    body: "The advocate you complain about must respond within 14 days. You will be told when a reply arrives.",
  },
  {
    icon: Clock,
    title: "Track progress",
    body: "See every step of your case — from filing to investigation, hearing, and decision — in one place.",
  },
];

export function Landing() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-slate-200 bg-white">
        <div className="container flex items-center justify-between py-4">
          <Link to="/" className="flex items-center gap-2 font-bold text-xl tracking-tight text-navy-900">
            <span className="text-teal-600">⚖</span>
            <span className="font-serif">Complaints Portal</span>
          </Link>
          <nav className="flex items-center gap-6">
            <Link to="/complaints/new" className="btn btn--primary text-sm">
              File a new complaint
            </Link>
            <Link to="/sign-in" className="text-sm font-medium text-slate-600 hover:text-navy-900">
              Staff sign in
            </Link>
          </nav>
        </div>
      </header>

      <section className="py-16 bg-slate-50">
        <div className="container text-center max-w-2xl mx-auto">
          <h1 className="text-3xl font-bold text-navy-900 mb-6">
            File a complaint against an advocate
          </h1>
          <p className="text-slate-600 text-lg mb-10 leading-relaxed">
            If an advocate has mishandled your money, refused to release your file, charged unfair fees, or
            acted unprofessionally, you can file a complaint here. It is free and you do not need a lawyer.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link to="/complaints/new" className="btn btn--primary px-8 py-3 text-lg">
              Start filing <ArrowRight size={20} />
            </Link>
            <Link to="/dashboard" className="btn btn--secondary px-8 py-3 text-lg">
              Track an existing case
            </Link>
          </div>
        </div>
      </section>

      <section className="py-16">
        <div className="container">
          <h2 className="text-2xl font-bold text-navy-900 mb-10 text-center">
            What happens when you file
          </h2>
          <div className="grid md:grid-cols-3 gap-8">
            {features.map((feature, i) => (
              <Card key={i}>
                <div className="w-10 h-10 rounded bg-teal-100 text-teal-600 flex items-center justify-center mb-4">
                  <feature.icon size={20} />
                </div>
                <h3 className="font-bold text-navy-900 mb-2">{feature.title}</h3>
                <p className="text-slate-600 text-sm leading-relaxed">{feature.body}</p>
              </Card>
            ))}
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-200 bg-slate-50 py-8 mt-auto">
        <div className="container text-center text-sm text-slate-500">
          <p>Prototype — not an official government site. Demonstration only.</p>
        </div>
      </footer>
    </div>
  );
}