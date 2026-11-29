import * as React from "react";
import { cn } from "@/lib/utils";

interface BadgeProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: "submitted" | "under-review" | "notice-issued" | "hearing" | "decided" | "closed" | "action-required" | "verified";
}

const variantMap: Record<string, string> = {
  submitted: "status-chip--submitted",
  "under-review": "status-chip--under-review",
  "notice-issued": "status-chip--notice-issued",
  hearing: "status-chip--hearing",
  decided: "status-chip--decided",
  closed: "status-chip--closed",
  "action-required": "status-chip--action-required",
  verified: "status-chip--verified",
};

function Badge({ className, variant, ...props }: BadgeProps) {
  return (
    <div
      className={cn("status-chip", variant ? variantMap[variant] : undefined, className)}
      {...props}
    />
  );
}

export { Badge };