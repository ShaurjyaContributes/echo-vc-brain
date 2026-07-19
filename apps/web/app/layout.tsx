import type { ReactNode } from "react";

export const metadata = { title: "ECHO", description: "The VC brain" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body style={{ fontFamily: "Inter, system-ui, sans-serif", margin: 0, color: "#223", background: "#fafafb" }}>
        <div style={{ maxWidth: 820, margin: "0 auto", padding: "32px 20px" }}>{children}</div>
      </body>
    </html>
  );
}
