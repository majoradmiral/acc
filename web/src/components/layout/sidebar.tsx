import * as React from "react";
import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  FileText,
  Shield,
  Bell,
  User,
  CheckCircle2,
} from "lucide-react";
import { cn } from "@/lib/utils";

const navItems = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/complaints", label: "My Complaints", icon: FileText },
  { href: "/evidence", label: "Evidence Vault", icon: Shield },
  { href: "/notices", label: "Notices", icon: Bell },
  { href: "/profile", label: "Profile & Verification", icon: User },
];

export function Sidebar({ label = "Main navigation" }: { label?: string }) {
  return (
    <nav className="p-4 space-y-1" aria-label={label}>
      {navItems.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.href}
            to={item.href}
            className={({ isActive }) =>
              cn(
                "navbar-item flex items-center gap-3 w-full text-left",
                isActive ? "navbar-item--active" : "",
              )
            }
          >
            <Icon size={18} aria-hidden="true" />
            <span>{item.label}</span>
          </NavLink>
        );
      })}
    </nav>
  );
}