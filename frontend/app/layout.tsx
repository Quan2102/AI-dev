import "@fontsource-variable/inter";
import type { Metadata, Viewport } from "next";
import { DemoBar } from "@/components/demo-bar";
import { THEME_SCRIPT } from "@/lib/preferences-script";
import "./globals.css";
import { Providers } from "./providers";

export const metadata: Metadata = {
  title: "StudyFlow AI",
  description: "Học từ tài liệu của bạn với câu trả lời có dẫn nguồn.",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="vi" suppressHydrationWarning>
      <head>
        {/* Constant string from our own code; hashed into the page CSP at build time. */}
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body className="font-sans">
        <Providers>
          <DemoBar />
          {children}
        </Providers>
      </body>
    </html>
  );
}
