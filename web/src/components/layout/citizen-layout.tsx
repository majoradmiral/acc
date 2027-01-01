import * as React from "react";
import { Outlet } from "react-router-dom";
import { Sidebar } from "./sidebar";
import { Topbar } from "./topbar";
import { QuickExit } from "./quick-exit";
import { AccessibilityPanel } from "@/components/accessibility/accessibility-panel";

export function CitizenLayout() {
  return (
    <div className="flex min-h-screen">
      <aside className="hidden lg:flex lg:w-64 flex-col border-r border-slate-200 bg-white">
        <Sidebar />
      </aside>
      <div className="flex-1 flex flex-col min-w-0">
        <Topbar />
        <div className="flex-1 overflow-y-auto p-4 lg:p-6">
          <Outlet />
        </div>
        <footer className="border-t border-slate-200 bg-slate-50 p-4 text-slate-500 text-sm" aria-label="site footer">
          <p className="text-center">
            Prototype byVerityCore — not an official government site. Demonstration only.
          </p>
        </footer>
      </div>
      <AccessibilityPanel />
    </div>
  );
}