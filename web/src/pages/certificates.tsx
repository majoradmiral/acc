import * as React from "react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export function Certificates() {
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-navy-900">
        Certificates of good standing
      </h1>
      <p className="text-slate-600">
        Request a certificate of good standing for an advocate on the roll.
      </p>
      <Card>
        <h2 className="font-bold text-navy-900 mb-3">Request certificate</h2>
        <p className="text-slate-600 text-sm mb-3">
          Certificates confirm an advocate&rsquo;s standing and are issued after
          a good-standing check through the LSK advocates roll adapter.
        </p>
        <div className="flex items-center gap-2">
          <Badge variant="verified">Good standing</Badge>
        </div>
      </Card>
    </div>
  );
}