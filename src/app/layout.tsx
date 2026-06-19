import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Persona-Adaptive Support Agent",
  description: "AI-powered customer support that adapts its tone to your persona.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
