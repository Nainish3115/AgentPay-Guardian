import type { Metadata } from "next";
import { Montserrat } from "next/font/google";
import "./globals.css";

const montserrat = Montserrat({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  display: "swap",
  variable: "--font-montserrat",
});

export const metadata: Metadata = {
  title: "AgentPay Guardian — AI Agent Payment Security",
  description:
    "Enterprise-grade security and policy decision layer for autonomous financial agents. Every AI-agent payment passes through Guardian before money moves.",
  keywords: [
    "AI agent security",
    "payment authorization",
    "fintech",
    "policy enforcement",
    "transaction monitoring",
  ],
  openGraph: {
    title: "AgentPay Guardian",
    description: "AI Agent Payment Security Control Plane",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={montserrat.variable}>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link
          rel="preconnect"
          href="https://fonts.gstatic.com"
          crossOrigin="anonymous"
        />
        <link
          href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className={montserrat.className}>{children}</body>
    </html>
  );
}
