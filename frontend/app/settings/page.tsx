import { SettingsForm } from "@/components/dashboard/settings-form";

export default function SettingsPage() {
  return (
    <div className="mx-auto max-w-3xl">
      <div className="mb-6">
        <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
        <p className="text-sm text-muted-foreground">
          Everything here is stored locally on this device. Nothing is ever sent anywhere else.
        </p>
      </div>
      <SettingsForm />
    </div>
  );
}
