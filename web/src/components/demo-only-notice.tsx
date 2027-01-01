export function DemoOnlyNotice() {
  return (
    <aside
      className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900"
      role="note"
      aria-label="Demo data notice"
    >
      <strong>Demo only:</strong> The cases, events, and dates on this page are
      synthetic examples. They are not connected to ACC case records and must
      not be used to make decisions or track a real complaint.
    </aside>
  );
}
