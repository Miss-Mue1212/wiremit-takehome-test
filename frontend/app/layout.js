import "./globals.css";

export const metadata = {
  title: "Wiremit Transfers",
  description: "Create and view Wiremit transfers",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
