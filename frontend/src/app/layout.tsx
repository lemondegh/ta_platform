import type { Metadata } from 'next';
import './globals.css';
import Sidebar from '@/components/layout/Sidebar';
import Header from '@/components/layout/Header';

export const metadata: Metadata = {
  title: 'AGV Text Analysis — Admin Dashboard',
  description: 'Premium admin dashboard for the AGV Text Analysis System',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ko">
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: `
              (function() {
                try {
                  const savedTheme = localStorage.getItem('theme');
                  // 기본값은 'light'로 설정 (사용자 불만 반영)
                  const theme = savedTheme === 'dark' ? 'dark' : 'light';
                  if (theme === 'dark') {
                    document.documentElement.classList.add('dark');
                  } else {
                    document.documentElement.classList.remove('dark');
                  }
                } catch (e) {
                  // Fallback to light
                  document.documentElement.classList.remove('dark');
                }
              })()
            `,
          }}
        />
      </head>
      <body className="bg-slate-950 text-slate-100 bg-dot-pattern bg-noise">
        <Sidebar />
        <div className="min-h-screen flex flex-col transition-all duration-300" style={{ marginLeft: '18rem' }}>
          <Header />
          <main className="flex-1 p-8 animate-fade-in">
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}
