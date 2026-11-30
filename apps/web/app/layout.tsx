import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'CampusPulse | Infrastructure Health',
  description: 'Campus infrastructure health, digital twins and reproducible simulation experiments.',
};
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
