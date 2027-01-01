import { Link } from "react-router-dom";
import { ArrowRight, BookOpenCheck, FileCheck2, ShieldCheck } from "lucide-react";

const features = [
  {
    icon: BookOpenCheck,
    title: "Explain what happened",
    body: "A guided preview helps you organise the key details in your own words, without requiring legal terms.",
  },
  {
    icon: FileCheck2,
    title: "Prepare supporting copies",
    body: "Review a checklist for identity, payment, correspondence, agreements, and relevant court papers.",
  },
  {
    icon: ShieldCheck,
    title: "Understand the next steps",
    body: "Explore a sample case timeline and see how a complainant-facing status view could work.",
  },
];

export function Landing() {
  return (
    <main id="main" className="mx-auto w-full max-w-7xl space-y-12 py-4 sm:py-8">
      <section className="relative overflow-hidden rounded-3xl bg-navy-900 px-6 py-10 text-white shadow-lg sm:px-10 sm:py-14 lg:px-14">
        <div aria-hidden="true" className="pointer-events-none absolute -right-20 -top-24 h-80 w-80 rounded-full border-[48px] border-teal-700/30" />
        <div className="relative max-w-3xl">
          <p className="mb-5 inline-flex rounded-full border border-teal-300/40 bg-teal-800/40 px-3 py-1 text-sm font-semibold text-teal-100">
            Advocates Complaints Commission · Prototype
          </p>
          <h1 className="max-w-2xl font-serif text-3xl font-bold leading-tight sm:text-4xl lg:text-5xl">
            A clearer way to prepare a complaint about an advocate.
          </h1>
          <p className="mt-5 max-w-2xl text-base leading-7 text-slate-200 sm:text-lg">
            Find out what information may help, organise your account, and review
            a sample of how case progress could be shown.
          </p>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row">
            <Link
              to="/complaints/new"
              className="btn btn--primary bg-white text-navy-900 hover:bg-slate-100"
            >
              Try the guided form <span className="text-sm font-normal">(demo)</span>
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
            <Link
              to="/dashboard"
              className="btn border border-white/40 bg-white/5 text-white hover:bg-white/10"
            >
              View sample case tracking
            </Link>
          </div>
          <p className="mt-6 max-w-2xl rounded-xl border border-amber-200/40 bg-amber-950/30 p-4 text-sm leading-6 text-amber-100">
            Demonstration only. Do not enter real personal information. The
            guided form does not submit or save answers; sample cases are not
            connected to ACC records.
          </p>
        </div>
      </section>

      <section aria-labelledby="portal-steps-heading">
        <div className="mb-6 flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="eyebrow">A guided starting point</p>
            <h2 id="portal-steps-heading" className="mt-2 font-serif text-2xl font-bold text-navy-900 sm:text-3xl">
              Start with the information you have
            </h2>
          </div>
          <Link to="/sign-in" className="font-semibold text-teal-800 underline decoration-teal-300 underline-offset-4">
            Staff demo sign-in
          </Link>
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          {features.map((feature, index) => (
            <article key={feature.title} className="portal-feature-card">
              <div className="mb-5 flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-teal-800">
                <feature.icon size={21} aria-hidden="true" />
              </div>
              <p className="mb-2 text-xs font-bold uppercase tracking-[0.14em] text-teal-800">
                {String(index + 1).padStart(2, "0")}
              </p>
              <h3 className="text-lg font-bold text-navy-900">{feature.title}</h3>
              <p className="mb-0 mt-2 text-sm leading-6 text-slate-600">{feature.body}</p>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}
