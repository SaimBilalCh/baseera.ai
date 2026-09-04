import type { Metadata } from "next";
import "@/styles/globals.css";
import localFont from "next/font/local";

export const sofia = localFont({
  src: [
    {
      path: "../../public/fonts/Sofia Pro UltraLight Az.otf",
      weight: "100",
      style: "normal",
    },
    {
      path: "../../public/fonts/Sofia Pro UltraLight Italic Az.otf",
      weight: "100",
      style: "italic",
    },
    {
      path: "../../public/fonts/Sofia Pro ExtraLight Az.otf",
      weight: "200",
      style: "normal",
    },
    {
      path: "../../public/fonts/Sofia Pro ExtraLight Italic Az.otf",
      weight: "200",
      style: "italic",
    },
    {
      path: "../../public/fonts/Sofia Pro Light Az.otf",
      weight: "300",
      style: "normal",
    },
    {
      path: "../../public/fonts/Sofia Pro Light Italic Az.otf",
      weight: "300",
      style: "italic",
    },
    {
      path: "../../public/fonts/Sofia Pro Regular Az.otf",
      weight: "400",
      style: "normal",
    },
    {
      path: "../../public/fonts/Sofia Pro Regular Italic Az.otf",
      weight: "400",
      style: "italic",
    },
    {
      path: "../../public/fonts/Sofia Pro Medium Az.otf",
      weight: "500",
      style: "normal",
    },
    {
      path: "../../public/fonts/Sofia Pro Medium Italic Az.otf",
      weight: "500",
      style: "italic",
    },
    {
      path: "../../public/fonts/Sofia Pro Semi Bold Az.otf",
      weight: "600",
      style: "normal",
    },
    {
      path: "../../public/fonts/Sofia Pro Semi Bold Italic Az.otf",
      weight: "600",
      style: "italic",
    },
    {
      path: "../../public/fonts/Sofia Pro Bold Az.otf",
      weight: "700",
      style: "normal",
    },
    {
      path: "../../public/fonts/Sofia Pro Bold Italic Az.otf",
      weight: "700",
      style: "italic",
    },
    {
      path: "../../public/fonts/Sofia Pro Black Az.otf",
      weight: "900",
      style: "normal",
    },
    {
      path: "../../public/fonts/Sofia Pro Black Italic Az.otf",
      weight: "900",
      style: "italic",
    },
  ],
  variable: "--font-sofia",
  display: "swap",
});

import { Providers } from "@/components/Providers";
import { Toaster } from "sonner";

export const metadata: Metadata = {
  title: "Baseera - Restoring Trust in Digital Media",
  description: "Detect and explain deepfakes in social media videos.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={sofia.variable}>
      <body className="font-sofia antialiased flex flex-col min-h-screen bg-(--primary) text-(--primary-foreground)">
        <Providers>
          <div className="flex-1">{children}</div>
          <Toaster position="top-center" richColors />
        </Providers>
      </body>
    </html>
  );
}
