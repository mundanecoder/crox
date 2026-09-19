import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Croxz News | Public-interest news reader",
  description:
    "Read public-interest news in Croxz with concise summaries, source links, and civic context across India, states, districts, and the world.",
  alternates: {
    canonical: "/news",
  },
  openGraph: {
    title: "Croxz News | Public-interest news reader",
    description:
      "Concise public-interest news with source links and civic context across India, states, districts, and the world.",
    url: "/news",
    images: [
      {
        url: "/croxz_og.png",
        width: 1365,
        height: 768,
        alt: "Croxz public-interest news reader",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Croxz News | Public-interest news reader",
    description:
      "Concise public-interest news with source links and civic context.",
    images: ["/croxz_og.png"],
  },
};

export default function NewsLayout({ children }: { children: ReactNode }) {
  return children;
}
