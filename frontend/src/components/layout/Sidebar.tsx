'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';

const navItems = [
  {
    href: '/',
    label: 'Dashboard',
    icon: '📊',
    description: 'System overview',
  },
  {
    href: '/dictionary',
    label: 'Dictionary',
    icon: '📖',
    description: 'Terms & categories',
  },
  {
    href: '/analysis',
    label: 'Analysis',
    icon: '🔬',
    description: 'Text analysis test',
  },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside 
      className="fixed left-4 top-4 bottom-4 w-64 flex flex-col z-40 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xl rounded-2xl transition-colors duration-300"
      style={{ width: '16rem' }}
    >
      {/* Content */}
      <div className="relative flex flex-col h-full">
        {/* Logo Area */}
        <div className="px-6 py-8 border-b border-slate-200 dark:border-slate-800/80">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-500 flex items-center justify-center text-white font-bold text-lg shadow-lg shadow-indigo-500/20">
              A
            </div>
            <div>
              <h1 className="font-bold text-slate-800 dark:text-slate-100 text-lg tracking-tight">AGV</h1>
              <p className="text-[10px] font-medium text-slate-500 uppercase tracking-[0.2em]">
                Text Analysis
              </p>
            </div>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-6 py-6 space-y-2 overflow-y-auto">
          <p className="px-3 mb-4 text-[10px] font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-[0.15em]">
            Menu
          </p>
          {navItems.map((item) => {
            const isActive =
              item.href === '/'
                ? pathname === '/'
                : pathname.startsWith(item.href);

            return (
              <Link
                key={item.href}
                href={item.href}
                className={`
                  group flex items-center gap-3.5 px-4 py-3 rounded-xl
                  transition-all duration-200 relative
                  ${
                    isActive
                      ? 'bg-indigo-600/10 dark:bg-indigo-500/10 text-indigo-600 dark:text-indigo-300'
                      : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/50'
                  }
                `}
              >
                {/* Active indicator */}
                {isActive && (
                  <div className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-6 bg-indigo-600 dark:bg-indigo-500 rounded-r-full" />
                )}

                <span className="text-lg">{item.icon}</span>
                <div className="flex-1 min-w-0">
                  <p className={`text-sm font-semibold ${isActive ? 'text-indigo-600 dark:text-indigo-400' : 'text-slate-700 dark:text-slate-300'}`}>
                    {item.label}
                  </p>
                  <p className="text-[10px] text-slate-400 dark:text-slate-500 group-hover:text-slate-600 dark:group-hover:text-slate-400 transition-colors truncate">
                    {item.description}
                  </p>
                </div>

                {isActive && (
                  <div className="w-1.5 h-1.5 rounded-full bg-indigo-600 dark:bg-indigo-400 animate-pulse-glow" />
                )}
              </Link>
            );
          })}
        </nav>

        {/* Footer */}
        <div className="px-6 py-6 border-t border-slate-200 dark:border-slate-800/80">
          <div className="bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800/50 rounded-xl px-4 py-3">
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
              <span className="text-xs text-slate-600 dark:text-slate-400 font-medium">System Online</span>
            </div>
            <p className="text-[10px] text-slate-400 dark:text-slate-500 mt-1.5">v1.0.0 · FastAPI Backend</p>
          </div>
        </div>
      </div>
    </aside>
  );
}
