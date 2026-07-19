import type { ReactNode } from "react";
import "./globals.css";
import { Sidebar } from "@/components/Sidebar";

export const metadata = { title: "ECHO — Founder Conviction Terminal", description: "The VC brain" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Fira+Code:wght@400;500;600&family=Fira+Sans:wght@300;400;500;600;700&display=swap"
        />
      </head>
      {/* suppressHydrationWarning: browser extensions inject nodes into <body> before hydration. */}
      <body suppressHydrationWarning>
        <div className="shell">
          <Sidebar />
          <div className="main">
            <div className="topbar">
              <span className="topbar-title">ECHO</span>
              <span className="topbar-sub">Founder credit-scoring · contradiction-checked decisions in under 24h</span>
            </div>
            <div className="content">{children}</div>
          </div>
        </div>
      </body>
    </html>
  );
}
