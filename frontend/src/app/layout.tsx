import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PromptCage — Prompt-Injection Containment Ops Console",
  description:
    "Four-layer prompt-injection containment gateway and evaluation harness (HLT-SEC-43, Team Velora).",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
