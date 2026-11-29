import * as React from "react";
import { LogOut } from "lucide-react";
import { Button } from "@/components/ui/button";

export function QuickExit() {
  return (
    <Button
      variant="destructive"
      size="sm"
      onClick={() => {
        window.location.replace("https://www.example.invalid");
        window.history.pushState(null, "", "/");
      }}
      aria-label="Quick exit — leaves this site immediately and clears history"
    >
      <LogOut size={16} /> Quick Exit
    </Button>
  );
}