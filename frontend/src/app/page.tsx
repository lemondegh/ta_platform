'use client';

import { useEffect, useState } from 'react';
import { getAnalysisHistory, getCategories, getTerms, submitAnalysis, pollAnalysisResult } from '@/lib/api';
import type { AnalysisHistoryItem, Category, AnalysisResult } from '@/types';

// ─── Stat Card ───
function StatCard({
  icon,
  label,
  value,
  change,
  color,
  delay,
}: {
  icon: string;
  label: string;
  value: string | number;
  change?: string;
  color: string;
  delay: string;
}) {
  const colorMap: Record<string, string> = {
    indigo: 'from-indigo-500/10 to-indigo-600/5 dark:from-indigo-500/20 dark:to-indigo-600/5 border-indigo-500/10 dark:border-indigo-500/20 text-indigo-600 dark:text-indigo-400',
    emerald: 'from-emerald-500/10 to-emerald-600/5 dark:from-emerald-500/20 dark:to-emerald-600/5 border-emerald-500/10 dark:border-emerald-500/20 text-emerald-600 dark:text-emerald-400',
    amber: 'from-amber-500/10 to-amber-600/5 dark:from-amber-500/20 dark:to-amber-600/5 border-amber-500/10 dark:border-amber-500/20 text-amber-600 dark:text-amber-400',
    violet: 'from-violet-500/10 to-violet-600/5 dark:from-violet-500/20 dark:to-violet-600/5 border-violet-500/10 dark:border-violet-500/20 text-violet-600 dark:text-violet-400',
    sky: 'from-sky-500/10 to-sky-600/5 dark:from-sky-500/20 dark:to-sky-600/5 border-sky-500/10 dark:border-sky-500/20 text-sky-600 dark:text-sky-400',
    rose: 'from-rose-500/10 to-rose-600/5 dark:from-rose-500/20 dark:to-rose-600/5 border-rose-500/10 dark:border-rose-500/20 text-rose-600 dark:text-rose-400',
  };

  return (
    <div
      className={`glass-card rounded-xl p-5 animate-slide-up ${delay} group cursor-default`}
    >
      <div className="flex items-start justify-between">
        <div className={`w-10 h-10 rounded-lg bg-gradient-to-br ${colorMap[color]} flex items-center justify-center text-lg border transition-all duration-300 group-hover:scale-110 group-hover:shadow-lg group-hover:shadow-indigo-500/5`}>
          {icon}
        </div>
        {change && (
          <span className="text-[10px] font-medium text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full">
            {change}
          </span>
        )}
      </div>
      <div className="mt-4">
        <p className="text-2xl font-bold text-slate-100 tabular-nums">{value}</p>
        <p className="text-xs text-slate-500 mt-0.5">{label}</p>
      </div>
    </div>
  );
}

// ─── Quick Analysis Widget ───
function QuickAnalysis() {
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<AnalysisResult | null>(null);

  const handleSubmit = async () => {
    if (!text.trim()) return;
    setLoading(true);
    setResult(null);
    try {
      const { document_id } = await submitAnalysis({ text });
      const analysisResult = await pollAnalysisResult(document_id);
      setResult(analysisResult);
    } catch {
      // Silently handle — demo mode
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="glass-card rounded-xl p-6 animate-slide-up stagger-4">
      <div className="flex items-center gap-2 mb-4">
        <span className="text-lg">⚡</span>
        <h3 className="font-semibold text-slate-100">Quick Analysis</h3>
      </div>
      <div className="space-y-3">
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Enter text to analyze..."
          className="input-glass resize-none h-24 text-sm"
          rows={3}
        />
        <button
          onClick={handleSubmit}
          disabled={loading || !text.trim()}
          className="btn-primary w-full text-sm disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
          {loading ? (
            <>
              <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              Analyzing...
            </>
          ) : (
            <>🔍 Analyze</>
          )}
        </button>
        {result && result.status === 'completed' && (
          <div className="mt-3 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20 animate-scale-in">
            <div className="flex items-center gap-2 mb-2">
              <span className="text-emerald-400">✓</span>
              <span className="text-xs font-medium text-emerald-400">Analysis Complete</span>
              <span className="text-[10px] text-slate-500 ml-auto">
                {result.processing_time_ms}ms
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Sentiment: <span className="text-slate-200 font-medium">{result.sentiment?.label}</span>
              {' · '}
              Attributes: <span className="text-slate-200 font-medium">{result.attributes?.length || 0}</span>
              {' · '}
              Tokens: <span className="text-slate-200 font-medium">{result.tokens?.length || 0}</span>
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Main Dashboard ───
export default function DashboardPage() {
  const [categories, setCategories] = useState<Category[]>([]);
  const [termCount, setTermCount] = useState(0);
  const [history, setHistory] = useState<AnalysisHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      try {
        const [cats, termsRes, historyRes] = await Promise.allSettled([
          getCategories(),
          getTerms({ page: 1, page_size: 1 }),
          getAnalysisHistory({ page: 1, page_size: 5 }),
        ]);
        if (cats.status === 'fulfilled') setCategories(cats.value);
        if (termsRes.status === 'fulfilled') setTermCount(termsRes.value.total);
        if (historyRes.status === 'fulfilled') setHistory(historyRes.value.items);
      } catch {
        // Demo mode — use placeholder data
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  const flatCategoryCount = (cats: Category[]): number => {
    let count = cats.length;
    cats.forEach((c) => {
      if (c.children) count += flatCategoryCount(c.children);
    });
    return count;
  };

  return (
    <div className="space-y-8 max-w-7xl">
      {/* Welcome Section */}
      <div className="animate-slide-up">
        <h1 className="text-2xl font-bold text-slate-100">
          Welcome back <span className="gradient-text">👋</span>
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Here&apos;s what&apos;s happening with your text analysis system today.
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          icon="📂"
          label="Categories"
          value={loading ? '—' : flatCategoryCount(categories)}
          color="indigo"
          delay="stagger-1"
        />
        <StatCard
          icon="📝"
          label="Dictionary Terms"
          value={loading ? '—' : termCount}
          color="emerald"
          delay="stagger-2"
        />
        <StatCard
          icon="📊"
          label="Analyses Run"
          value={loading ? '—' : history.length > 0 ? `${history.length}+` : '0'}
          color="violet"
          delay="stagger-3"
        />
        <StatCard
          icon="⚡"
          label="System Status"
          value={loading ? '—' : 'Online'}
          change="Active"
          color="emerald"
          delay="stagger-4"
        />
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent History */}
        <div className="lg:col-span-2 glass-card rounded-xl p-6 animate-slide-up stagger-3">
          <div className="flex items-center justify-between mb-5">
            <div className="flex items-center gap-2">
              <span className="text-lg">📋</span>
              <h3 className="font-semibold text-slate-100">Recent Analyses</h3>
            </div>
            <a
              href="/analysis"
              className="text-xs text-indigo-400 hover:text-indigo-300 transition-colors"
            >
              View All →
            </a>
          </div>

          {loading ? (
            <div className="space-y-3">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-16 rounded-lg shimmer" />
              ))}
            </div>
          ) : history.length > 0 ? (
            <div className="space-y-2">
              {history.map((item) => (
                <div
                  key={item.document_id}
                  className="flex items-center gap-4 p-3 rounded-lg bg-slate-800/30 hover:bg-slate-800/50 transition-colors group"
                >
                  <div
                    className={`w-2 h-2 rounded-full ${
                      item.status === 'completed'
                        ? 'bg-emerald-400'
                        : item.status === 'failed'
                        ? 'bg-rose-400'
                        : 'bg-amber-400 animate-pulse'
                    }`}
                  />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-slate-200 truncate">
                      {(item.raw_text_preview || item.original_text || '').slice(0, 80)}
                      {(item.raw_text_preview || item.original_text || '').length > 80 ? '...' : ''}
                    </p>
                    <div className="flex items-center gap-3 mt-1">
                      <span className="text-[10px] text-slate-500">
                        {new Date(item.created_at).toLocaleString('ko-KR')}
                      </span>
                      {item.processing_time_ms !== undefined && item.processing_time_ms !== null && (
                        <>
                          <span className="text-[10px] text-slate-600">·</span>
                          <span className="text-[10px] text-slate-500">
                            {item.processing_time_ms}ms
                          </span>
                        </>
                      )}
                      {item.sentiment_label && (
                        <>
                          <span className="text-[10px] text-slate-600">·</span>
                          <span className={`tag text-[10px] ${
                            item.sentiment_label === 'positive'
                              ? 'tag-emerald'
                              : item.sentiment_label === 'negative'
                              ? 'tag-rose'
                              : ''
                          }`}>
                            {item.sentiment_label}
                          </span>
                        </>
                      )}
                    </div>
                  </div>
                  <span className="text-xs text-slate-600 group-hover:text-indigo-400 transition-colors">
                    →
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-12">
              <span className="text-4xl block mb-3">🔍</span>
              <p className="text-sm text-slate-500">No analysis history yet</p>
              <p className="text-xs text-slate-600 mt-1">
                Submit your first text analysis to get started
              </p>
            </div>
          )}
        </div>

        {/* Quick Analysis */}
        <QuickAnalysis />
      </div>

      {/* Module Status */}
      <div className="glass-card rounded-xl p-6 animate-slide-up stagger-5">
        <div className="flex items-center gap-2 mb-5">
          <span className="text-lg">🧩</span>
          <h3 className="font-semibold text-slate-100">System Modules</h3>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {[
            { name: 'Dictionary Engine', status: 'active', icon: '📖' },
            { name: 'NLP Pipeline', status: 'active', icon: '🧠' },
            { name: 'Sentiment Analyzer', status: 'active', icon: '💬' },
            { name: 'Attribute Extractor', status: 'active', icon: '🏷️' },
          ].map((mod) => (
            <div
              key={mod.name}
              className="flex items-center gap-3 p-3 rounded-lg bg-slate-800/30 border border-slate-700/30 hover:border-indigo-500/20 transition-all duration-200 group"
            >
              <span className="text-lg group-hover:scale-110 transition-transform duration-200">
                {mod.icon}
              </span>
              <div className="flex-1 min-w-0">
                <p className="text-sm text-slate-300 font-medium">{mod.name}</p>
                <div className="flex items-center gap-1.5 mt-0.5">
                  <div className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                  <span className="text-[10px] text-emerald-400 capitalize">{mod.status}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
