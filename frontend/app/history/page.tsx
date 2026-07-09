import { HistoryTable } from "@/components/dashboard/history-table";

export default function HistoryPage() {
  return (
    <div className="mx-auto max-w-4xl">
      <div className="mb-6">
        <h1 className="text-2xl font-semibold tracking-tight">History</h1>
        <p className="text-sm text-muted-foreground">
          Every record here is stored in a local SQLite database on this device -- never uploaded anywhere.
        </p>
      </div>
      <HistoryTable />
    </div>
  );
}
