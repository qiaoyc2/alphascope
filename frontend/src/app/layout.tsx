import type { Metadata } from "next";
import type { ReactNode } from "react";
import "@fontsource-variable/inter";
import "./globals.css";
import { WorkspaceProvider } from "@/features/workspace/provider";
import { Shell } from "@/components/layout/shell";

export const metadata: Metadata = {
  title: { default: "AlphaScope", template: "%s | AlphaScope" },
  description: "Local financial research workspace",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en"><body className="font-sans antialiased">
    <WorkspaceProvider><Shell>{children}</Shell></WorkspaceProvider>
  </body></html>;
}
