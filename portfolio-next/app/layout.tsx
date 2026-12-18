import type { Metadata } from 'next';

import './globals.css';

export const metadata: Metadata = {
  title: 'Abdirahman Abdiaziz — Solutions Engineer',
  description:
    'Solutions engineer in Bristol. I scope requirements, design solutions, document them properly, and build the thing.',
  openGraph: {
    title: 'Abdirahman Abdiaziz — Solutions Engineer',
    description: 'Requirements, solution design and delivery. Nine systems built and documented.',
    type: 'website',
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en-GB" className="scroll-smooth">
      <body className="overflow-x-hidden antialiased">{children}</body>
    </html>
  );
}
