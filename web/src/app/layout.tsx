import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Evonic AI Orchestrator",
  description: "Specialty Nutrition partner discovery — Phase 1 MVP",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="min-h-screen">{children}</body>
    </html>
  );
}
