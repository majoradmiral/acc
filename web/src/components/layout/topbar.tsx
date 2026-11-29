import * as React from "react";
import { NavLink } from "react-router-dom";
import { Bell, LogOut, Menu, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { QuickExit } from "./quick-exit";

export function Topbar() {
  const [mobileMenuOpen, setMobileMenuOpen] = React.useState(false);

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur supports-[backdrop-filter]:bg-white/60">
      <div className="flex items-center justify-between gap-4 px-4 py-3">
        <div className="flex items-center gap-3">
          <button
            type="button"
            className="lg:hidden p-2 text-slate-600 hover:text-navy-900"
            onClick={() => setMobileMenuOpen((m) => !m)}
            aria-expanded={mobileMenuOpen}
            aria-controls="mobile-menu"
          >
            <Menu size={20} />
          </button>
          <NavLink
            to="/dashboard"
            className="flex items-center gap-2 font-bold text-xl tracking-tight text-navy-900"
          >
            <span className="text-teal-600">⚖</span>
            <span className="font-serif">Complaints Portal</span>
          </NavLink>
        </div>

        <div className="hidden lg:flex items-center gap-4 ml-auto">
          <Button variant="ghost" size="sm" asChild>
            <a href="/complaints/new" className="flex items-center gap-2">
              <Plus size={16} /> <span className="font-semibold">File new complaint</span>
            </a>
          </Button>
          <button className="relative p-2 text-slate-600 hover:text-navy-900" aria-label="Notifications">
            <Bell size={20} />
          </button>
          <QuickExit />
          <button className="text-sm font-medium text-slate-600 hover:text-navy-900">Log out</button>
        </div>
      </div>

      {mobileMenuOpen && (
        <div id="mobile-menu" className="lg:hidden border-t border-slate-200 bg-white p-4 space-y-2">
          <Button variant="ghost" asChild className="w-full justify-start text-teal-600 font-semibold">
            <a href="/complaints/new" className="flex items-center gap-2">
              <Plus size={16} /> File new complaint
            </a>
          </Button>
          <button className="w-full justify-start text-sm font-medium text-slate-600 hover:bg-slate-50 p-3 rounded">
            Log out
          </button>
        </div>
      )}
    </header>
  );
}