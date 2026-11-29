import * as React from "react";
import { cn } from "@/lib/utils";

type ProgressProps = React.HTMLAttributes<HTMLDivElement> & { value?: number };

export function Progress({ value = 0, className, ...props }: ProgressProps) {
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div className={cn("w-full bg-slate-200 rounded-full h-2", className)} {...props}>
      <div className="bg-teal-600 h-2 rounded-full" style={{ width: `${clamped}%` }} />
    </div>
  );
}
