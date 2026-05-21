'use client';

import Link from 'next/link';

export default function NotFound() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] text-center px-4 animate-scale-in">
      <span className="text-6xl mb-4">🔍</span>
      <h2 className="text-2xl font-bold text-slate-100 mb-2">Page Not Found</h2>
      <p className="text-sm text-slate-500 max-w-md mb-6">
        The page you are looking for does not exist or has been moved.
      </p>
      <Link href="/" className="btn-primary text-sm px-5 py-2">
        Back to Dashboard
      </Link>
    </div>
  );
}
