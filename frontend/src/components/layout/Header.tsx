'use client';

import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';

const pageTitles: Record<string, { title: string; subtitle: string }> = {
  '/': { title: 'Dashboard', subtitle: 'System overview and quick actions' },
  '/dictionary': { title: 'Dictionary Management', subtitle: 'Manage categories and terms' },
  '/analysis': { title: 'Analysis Test', subtitle: 'Submit and analyze text' },
};

export default function Header() {
  const pathname = usePathname();
  const pageInfo = pageTitles[pathname] || pageTitles['/'];
  const [theme, setTheme] = useState<'light' | 'dark'>('light');

  useEffect(() => {
    const isDark = document.documentElement.classList.contains('dark');
    setTheme(isDark ? 'dark' : 'light');
  }, []);

  const toggleTheme = () => {
    const nextTheme = theme === 'light' ? 'dark' : 'light';
    setTheme(nextTheme);
    if (nextTheme === 'dark') {
      document.documentElement.classList.add('dark');
      localStorage.setItem('theme', 'dark');
    } else {
      document.documentElement.classList.remove('dark');
      localStorage.setItem('theme', 'light');
    }
  };

  return (
    <header className="sticky top-0 z-30 glass-strong border-b border-slate-700/50">
      <div className="flex items-center justify-between h-16 px-8">
        {/* Page Title */}
        <div>
          <h2 className="text-lg font-semibold text-slate-100">{pageInfo.title}</h2>
          <p className="text-xs text-slate-500">{pageInfo.subtitle}</p>
        </div>

        {/* Right Actions */}
        <div className="flex items-center gap-3">
          {/* Search */}
          <div className="relative">
            <span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500 text-sm">
              🔍
            </span>
            <input
              type="text"
              placeholder="Search..."
              className="input-glass pl-9 pr-4 py-2 w-56 text-sm"
            />
            <kbd className="absolute right-3 top-1/2 -translate-y-1/2 text-[10px] text-slate-600 bg-slate-800 px-1.5 py-0.5 rounded border border-slate-700">
              ⌘K
            </kbd>
          </div>

          {/* Theme Toggle */}
          <button
            onClick={toggleTheme}
            className="btn-ghost relative p-2 rounded-lg flex items-center justify-center transition-all duration-200 hover:scale-105 active:scale-95"
            title={theme === 'light' ? '다크 모드로 전환' : '라이트 모드로 전환'}
          >
            <span className="text-lg">{theme === 'light' ? '🌙' : '☀️'}</span>
          </button>

          {/* Notification Bell */}
          <button className="btn-ghost relative p-2 rounded-lg">
            <span className="text-lg">🔔</span>
            <span className="absolute top-1 right-1 w-2 h-2 bg-indigo-500 rounded-full" />
          </button>

          {/* User Avatar */}
          <div className="flex items-center gap-2 ml-2 pl-3 border-l border-slate-700/50">
            <div className="w-8 h-8 rounded-full bg-gradient-to-br from-indigo-500 to-violet-500 flex items-center justify-center text-xs font-bold text-white">
              A
            </div>
            <div className="hidden lg:block">
              <p className="text-sm font-medium text-slate-200">Admin</p>
              <p className="text-[10px] text-slate-500">Administrator</p>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
