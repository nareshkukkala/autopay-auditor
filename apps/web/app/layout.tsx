import "./globals.css";
import { SessionProvider } from "./session";

export const metadata = { title: "AutoPay Auditor", description: "Find recurring payments in your bank statements" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <SessionProvider>{children}</SessionProvider>
      </body>
    </html>
  );
}
