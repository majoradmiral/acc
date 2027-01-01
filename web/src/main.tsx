import React from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";

import { CitizenLayout } from "@/components/layout/citizen-layout";
import { StaffLayout } from "@/components/layout/staff-layout";
import { Landing } from "@/pages/landing";
import { OfficerWorkbench } from "@/pages/officer-workbench";
import { GroundsGuidance } from "@/pages/grounds-guidance";
import { Certificates } from "@/pages/certificates";
import { SignIn } from "@/pages/sign-in";
import { Dashboard } from "@/pages/dashboard";
import { ComplaintsList } from "@/pages/complaints-list";
import { ComplaintDetail } from "@/pages/complaint-detail";
import { ComplaintNew } from "@/pages/complaint-new";
import { EvidenceVault } from "@/pages/evidence-vault";
import { Notices } from "@/pages/notices";
import { Profile } from "@/pages/profile";
import { StaffDashboard } from "@/pages/staff-dashboard";
import { ManagementQueues } from "@/pages/management-queues";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<CitizenLayout />}>
          <Route index element={<Landing />} />
          <Route path="public" element={<Landing />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="complaints" element={<ComplaintsList />} />
          <Route path="complaints/new" element={<ComplaintNew />} />
          <Route path="complaints/:caseId" element={<ComplaintDetail />} />
          <Route path="grounds" element={<GroundsGuidance />} />
          <Route path="certificates" element={<Certificates />} />
          <Route path="evidence" element={<EvidenceVault />} />
          <Route path="notices" element={<Notices />} />
          <Route path="profile" element={<Profile />} />
        </Route>
        <Route path="/sign-in" element={<SignIn />} />
        <Route path="staff" element={<StaffLayout />}>
          <Route index element={<StaffDashboard />} />
          <Route path="workbench" element={<OfficerWorkbench />} />
          <Route path="queues" element={<ManagementQueues />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

const rootElement = document.getElementById("root");
if (rootElement) {
  createRoot(rootElement).render(
    <React.StrictMode>
      <App />
    </React.StrictMode>,
  );
}
