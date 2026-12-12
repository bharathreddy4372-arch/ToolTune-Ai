import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ToolTune — LLM Tool Selection Evaluation & Optimization Platform",
  description:
    "Production-level developer infrastructure for LLM agent reliability, automated description optimization, regression testing, and evidence-based deployment.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#080c14] text-slate-100 antialiased selection:bg-cyan-500/20 selection:text-cyan-200">
        {children}
      </body>
    </html>
  );
}
