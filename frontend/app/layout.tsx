import type { Metadata } from "next";

import { Providers } from "@/app/providers";
import { AppShell } from "@/components/layout/app-shell";

import "./globals.css";

export const metadata: Metadata = {
  title: "EdgeGuard -- Local Privacy Monitor",
  description:
    "Privacy-first, fully offline screen-monitoring assistant that watches your screen locally and warns you before sensitive information leaks. Processing happens entirely on this device -- no data ever leaves your computer.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <Providers>
          <AppShell>{children}</AppShell>
        </Providers>
      </body>
    </html>
  );
}
