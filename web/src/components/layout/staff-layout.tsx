import * as React from "react";
import { Outlet } from "react-router-dom";
import { AccessibilityPanel } from "@/components/accessibility/accessibility-panel";

export function StaffLayout() {
  return (
    <div className="flex min-h-screen">
      <header className="staff-header h-16 px-6 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-3">
          <span className="font-bold text-xl tracking-tight">Complaints Portal</span>
          <span className="ml-2 text-xs font-medium bg-teal-500/10 text-teal-400 px-2 py-0.5 rounded">
            STAFF CONSOLE
          </span>
        </div>
        <nav className="flex items-center gap-4">
          <a href="/dashboard" className="text-sm font-medium hover:text-teal-400 transition">
            Dashboard
          </a>
          <a href="/cases" className="text-sm font-medium hover:text-teal-400 transition">
            Cases
          </a>
        </nav>
      </header>
      <div className="flex-1 overflow-y-auto p-6">
        <Outlet />
      </div>
      <AccessibilityPanel />
    </div>
  );
}