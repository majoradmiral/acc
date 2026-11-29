import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cn } from "@/lib/utils";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "default" | "secondary" | "destructive" | "ghost";
  size?: "default" | "sm";
  asChild?: boolean;
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    const variants = {
      default: "btn btn--primary",
      secondary: "btn btn--secondary",
      destructive: "btn btn--danger",
      ghost: "btn btn--ghost",
    };
    const sizes = {
      default: "px-4 py-2",
      sm: "px-3 py-1.5 text-sm",
    };
    return (
      <Comp
        className={cn(variants[variant ?? "default"], sizes[size ?? "default"], className)}
        ref={ref}
        {...props}
      />
    );
  },
);
Button.displayName = "Button";

export { Button };