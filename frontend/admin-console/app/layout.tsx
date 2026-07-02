import type { Metadata } from "next";
import { Geist, Geist_Mono, Poppins, Inter } from "next/font/google";
import "./globals.css";
import { AuthProvider } from "./context/AuthContext";
import DashboardLayout from "./DashboardLayout";
import * as Sentry from "@sentry/nextjs";

// Initialize Sentry for the browser
if (typeof window !== "undefined") {
  Sentry.init({
    dsn: process.env.NEXT_PUBLIC_SENTRY_DSN || "https://placeholder-dsn@sentry.io/123",
    integrations: [Sentry.replayIntegration()],
    // Session Replay
    replaysSessionSampleRate: 0.1,
    replaysOnErrorSampleRate: 1.0,
  });
}

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

const poppins = Poppins({
  variable: "--font-poppins",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
});

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "Vocalis Institutional AI",
  description: "Institutional Intelligence & Orchestration Console",
};

import Providers from "./providers";
import { PulseProvider } from "./context/PulseContext";

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    // suppressHydrationWarning: the inline script sets data-design-mode before React
    // loads, so the attribute will differ between server and client renders — this is
    // intentional and safe to suppress.
    <html lang="en" suppressHydrationWarning>
      <head>
        {/* 
          Theme bootstrap script — runs synchronously before ANY CSS or React JS.
          This is the only reliable way to eliminate the 'classic → modern' flash
          in Next.js SSR. Approach: read localStorage, set attribute immediately.
        */}
        <script
          dangerouslySetInnerHTML={{
            __html: `
              try {
                var m = localStorage.getItem('design-mode');
                document.documentElement.setAttribute(
                  'data-design-mode',
                  m === 'modern' ? 'modern' : 'classic'
                );
              } catch(e) {}
            `,
          }}
        />
      </head>
      <body
        className={`${geistSans.variable} ${geistMono.variable} ${poppins.variable} ${inter.variable} antialiased`}
      >
        <AuthProvider>
          <PulseProvider>
            <Providers>
              <DashboardLayout>{children}</DashboardLayout>
            </Providers>
          </PulseProvider>
        </AuthProvider>
      </body>
    </html>
  );
}
