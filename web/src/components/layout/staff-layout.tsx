import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { LogOut } from "lucide-react";
import { DEMO_ROLE_KEY, DEMO_TOKEN_KEY } from "@/lib/api";
import { AccessibilityPanel } from "@/components/accessibility/accessibility-panel";

export function StaffLayout() {
  const navigate = useNavigate();

  function logOut() {
    window.sessionStorage.removeItem(DEMO_TOKEN_KEY);
    window.sessionStorage.removeItem(DEMO_ROLE_KEY);
    navigate("/sign-in");
  }

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `staff-nav-link${isActive ? " staff-nav-link--active" : ""}`;

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <a className="skip-link" href="#main">Skip to main content</a>
      <header className="staff-header sticky top-0 z-40 shadow-sm">
        <div className="mx-auto flex w-full max-w-screen-2xl flex-col gap-3 px-4 py-3 sm:px-6 lg:flex-row lg:items-center lg:justify-between lg:px-8">
          <div className="flex items-center justify-between gap-4">
            <NavLink to="/staff/workbench" className="flex items-center gap-3 text-white no-underline">
              <span aria-hidden="true" className="grid h-10 w-10 place-items-center rounded-xl bg-white/10 text-lg text-teal-300">⚖</span>
              <span>
                <span className="block font-serif text-lg font-bold leading-tight">ACC Workbench</span>
                <span className="block text-xs text-slate-300">byVerityCore · Staff console</span>
              </span>
            </NavLink>
            <button type="button" className="staff-logout lg:hidden" onClick={logOut}>
              <LogOut size={16} aria-hidden="true" />
              Log out
            </button>
          </div>
          <nav aria-label="Staff navigation" className="flex flex-wrap items-center gap-1">
            <NavLink to="/staff/workbench" end className={linkClass}>Case workbench</NavLink>
            <NavLink to="/staff" end className={linkClass}>Registry intake</NavLink>
            <NavLink to="/staff/queues" className={linkClass}>Division queues</NavLink>
            <NavLink to="/" className={linkClass}>Applicant portal</NavLink>
            <button type="button" className="staff-logout hidden lg:inline-flex" onClick={logOut}>
              <LogOut size={16} aria-hidden="true" />
              Log out
            </button>
          </nav>
        </div>
      </header>
      <main id="main" className="mx-auto w-full max-w-screen-2xl flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
        <Outlet />
      </main>
      <footer className="border-t border-slate-200 bg-white px-4 py-3 text-center text-xs text-slate-500">
        Demonstration only · No official ACC case records or credentials
      </footer>
      <AccessibilityPanel />
    </div>
  );
}