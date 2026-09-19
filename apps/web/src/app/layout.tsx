import { ClerkProvider } from "@clerk/nextjs";
import type { Metadata } from "next";
import { Geist, Newsreader } from "next/font/google";
import type { ReactNode } from "react";
import { CroxQueryProvider } from "@/components/app/crox-query-provider";
import { OnboardingRouteGate } from "@/components/app/onboarding-route-gate";
import { CroxUserProvider } from "@/hooks/current-crox-user-provider";
import "maplibre-gl/dist/maplibre-gl.css";
import "./globals.css";

const geist = Geist({
  subsets: ["latin"],
  variable: "--font-geist",
  display: "swap",
});

const newsreader = Newsreader({
  subsets: ["latin"],
  variable: "--font-newsreader",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL(
    process.env.NEXT_PUBLIC_CROX_APP_URL ?? "https://try.croxz.in",
  ),
  title: "Croxz | Public issues. Public accountability.",
  description:
    "Croxz turns public issues into rooms for evidence, expert help, discussion, and accountable action.",
  openGraph: {
    title: "Croxz | Public issues. Public accountability.",
    description:
      "Croxz turns public issues into rooms for evidence, expert help, discussion, and accountable action.",
    images: [
      {
        url: "/croxz_og.png",
        width: 1365,
        height: 768,
        alt: "Croxz public accountability platform",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Croxz | Public issues. Public accountability.",
    description:
      "Croxz turns public issues into rooms for evidence, expert help, discussion, and accountable action.",
    images: ["/croxz_og.png"],
  },
  icons: {
    icon: "/croxz-logo.svg",
    shortcut: "/croxz-logo.svg",
    apple: "/croxz-logo.svg",
  },
};

const themeInitScript = `
(() => {
  try {
    const root = document.documentElement;
    const brand = window.localStorage.getItem("crox-brand-theme");
    const radius = window.localStorage.getItem("crox-radius-theme");
    const mode = window.localStorage.getItem("crox-mode-theme");
    const allowedBrands = new Set(["deep-teal", "red", "violet", "zinc", "sky", "purple", "emerald", "cyan"]);
    const allowedRadii = new Set(["none", "sm", "md", "lg"]);

    if (brand && allowedBrands.has(brand)) root.dataset.brand = brand;
    if (radius && allowedRadii.has(radius)) root.dataset.radius = radius;

    if (mode === "light" || mode === "dark") {
      root.classList.toggle("dark", mode === "dark");
      root.style.colorScheme = mode;
    }
  } catch {}
})();
`;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html
      lang="en"
      className={`${geist.variable} ${newsreader.variable} dark h-full antialiased`}
      style={{ colorScheme: "dark" }}
      suppressHydrationWarning
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
      </head>
      <body className="flex min-h-full flex-col bg-background text-foreground">
        <ClerkProvider>
          <CroxQueryProvider>
            <CroxUserProvider>
              <OnboardingRouteGate>{children}</OnboardingRouteGate>
            </CroxUserProvider>
          </CroxQueryProvider>
        </ClerkProvider>
      </body>
    </html>
  );
}
