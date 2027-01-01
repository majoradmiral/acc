export type DemoNotice = {
  servedAt: string;
  dueAt: string;
  status: string;
};

export type DemoTimelineEvent = {
  id: string;
  title: string;
  date: string;
};

export type DemoComplaint = {
  id: string;
  respondent: string;
  filedAt: string;
  state: string;
  statusLabel: string;
  badgeVariant: "submitted" | "under-review" | "notice-issued";
  notice: DemoNotice | null;
  timeline: DemoTimelineEvent[];
};

export const demoComplaints: DemoComplaint[] = [
  {
    id: "DEMO-001",
    respondent: "Sample Advocate A",
    filedAt: "2026-12-01",
    state: "NOTICE_ISSUED",
    statusLabel: "Notice issued",
    badgeVariant: "notice-issued",
    notice: {
      servedAt: "2026-12-08",
      dueAt: "2026-12-22",
      status: "Awaiting response",
    },
    timeline: [
      { id: "submitted", title: "Complaint submitted", date: "2026-12-01" },
      { id: "registered", title: "Case registered", date: "2026-12-04" },
      { id: "notice", title: "Notice served", date: "2026-12-08" },
    ],
  },
  {
    id: "DEMO-002",
    respondent: "Sample Advocate B",
    filedAt: "2026-11-20",
    state: "UNDER_INVESTIGATION",
    statusLabel: "Under investigation",
    badgeVariant: "under-review",
    notice: {
      servedAt: "2026-11-24",
      dueAt: "2026-12-08",
      status: "Response received; review complete",
    },
    timeline: [
      { id: "submitted", title: "Complaint submitted", date: "2026-11-20" },
      { id: "registered", title: "Case registered", date: "2026-11-23" },
      { id: "notice", title: "Notice served", date: "2026-11-24" },
      { id: "reply", title: "Response received and reviewed", date: "2026-12-05" },
      { id: "investigation", title: "Investigation started", date: "2026-12-06" },
    ],
  },
  {
    id: "DEMO-003",
    respondent: "Sample Advocate C",
    filedAt: "2026-12-10",
    state: "SUBMITTED",
    statusLabel: "Submitted",
    badgeVariant: "submitted",
    notice: null,
    timeline: [
      { id: "submitted", title: "Complaint submitted", date: "2026-12-10" },
    ],
  },
];

export function formatDemoDate(value: string): string {
  return new Intl.DateTimeFormat("en-KE", {
    dateStyle: "medium",
    timeZone: "UTC",
  }).format(new Date(`${value}T00:00:00Z`));
}

export function getDemoComplaint(caseId: string | undefined): DemoComplaint | undefined {
  return demoComplaints.find((complaint) => complaint.id === caseId);
}
