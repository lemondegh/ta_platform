'use client';

import { useState } from 'react';
import { submitAnalysis, pollAnalysisResult } from '@/lib/api';
import type { AnalysisResult, TokenInfo, AttributeInfo } from '@/types';

// ══════════════════════════════════════
// Token Chip List
// ══════════════════════════════════════

function TokenChipList({ tokens }: { tokens: TokenInfo[] }) {
  const posColorMap: Record<string, string> = {
    NOUN: 'bg-indigo-500/10 dark:bg-indigo-500/15 text-indigo-600 dark:text-indigo-300 border-indigo-500/20',
    VERB: 'bg-emerald-500/10 dark:bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border-emerald-500/20',
    ADJ: 'bg-amber-500/10 dark:bg-amber-500/15 text-amber-600 dark:text-amber-300 border-amber-500/20',
    ADV: 'bg-sky-500/10 dark:bg-sky-500/15 text-sky-600 dark:text-sky-300 border-sky-500/20',
    PROPN: 'bg-violet-500/10 dark:bg-violet-500/15 text-violet-600 dark:text-violet-300 border-violet-500/20',
  };

  return (
    <div className="flex flex-wrap gap-1.5">
      {tokens.map((token, i) => {
        const colorClass = posColorMap[token.pos] || 'bg-slate-700/50 text-slate-400 border-slate-600/50';
        return (
          <span
            key={`${token.text}-${i}`}
            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs border transition-all duration-150 hover:scale-105 cursor-default ${
              token.is_stop ? 'opacity-40' : ''
            } ${colorClass}`}
            title={`POS: ${token.pos} | Lemma: ${token.lemma} | Stop: ${token.is_stop}`}
          >
            <span className="font-medium">{token.text}</span>
            <span className="text-[9px] opacity-60 uppercase">{token.pos}</span>
          </span>
        );
      })}
    </div>
  );
}

// ══════════════════════════════════════
// Attribute Table
// ══════════════════════════════════════

function AttributeTable({ attributes }: { attributes: AttributeInfo[] }) {
  const sorted = [...attributes].sort((a, b) => b.score - a.score);

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-slate-700/50 bg-slate-800/10 dark:bg-slate-800/20">
            <th className="text-left py-2.5 px-3 text-xs font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider">
              Attribute
            </th>
            <th className="text-left py-2.5 px-3 text-xs font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider">
              Category
            </th>
            <th className="text-left py-2.5 px-3 text-xs font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider w-48">
              Score
            </th>
            <th className="text-left py-2.5 px-3 text-xs font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider">
              Matched Terms
            </th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((attr, i) => {
            const percentage = Math.round(attr.score * 100);
            return (
              <tr
                key={`${attr.attribute}-${i}`}
                className="border-b border-slate-800/30 hover:bg-slate-800/10 dark:hover:bg-slate-800/20 transition-colors"
              >
                <td className="py-2.5 px-3">
                  <span className="text-slate-200 font-medium">{attr.attribute}</span>
                </td>
                <td className="py-2.5 px-3">
                  <span className="tag text-[10px]">{attr.category}</span>
                </td>
                <td className="py-2.5 px-3">
                  <div className="flex items-center gap-2">
                    <div className="flex-1 h-1.5 bg-slate-800 rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-violet-500 transition-all duration-500"
                        style={{ width: `${percentage}%` }}
                      />
                    </div>
                    <span className="text-xs font-mono text-indigo-600 dark:text-indigo-400 w-10 text-right">
                      {percentage}%
                    </span>
                  </div>
                </td>
                <td className="py-2.5 px-3">
                  <div className="flex flex-wrap gap-1">
                    {attr.matched_terms.map((t) => (
                      <span key={t} className="tag-emerald tag text-[10px]">
                        {t}
                      </span>
                    ))}
                  </div>
                </td>
              </tr>
            );
          })}
          {sorted.length === 0 && (
            <tr>
              <td colSpan={4} className="py-8 text-center text-slate-500 text-sm">
                No attributes detected
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

// ══════════════════════════════════════
// Sentiment Visualization
// ══════════════════════════════════════

function SentimentDisplay({ sentiment }: { sentiment: AnalysisResult['sentiment'] }) {
  if (!sentiment) return null;

  const labelColorMap: Record<string, string> = {
    positive: 'text-emerald-600 dark:text-emerald-400',
    negative: 'text-rose-600 dark:text-rose-400',
    neutral: 'text-slate-500 dark:text-slate-400',
  };

  const bars = [
    { label: 'Positive', value: sentiment.positive, color: 'from-emerald-500 to-emerald-400' },
    { label: 'Neutral', value: sentiment.neutral, color: 'from-slate-500 to-slate-400' },
    { label: 'Negative', value: sentiment.negative, color: 'from-rose-500 to-rose-400' },
  ];

  return (
    <div className="space-y-4">
      {/* Label + Confidence */}
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2">
          <span className="text-2xl">
            {sentiment.label === 'positive' ? '😊' : sentiment.label === 'negative' ? '😞' : '😐'}
          </span>
          <div>
            <p className={`text-lg font-bold capitalize ${labelColorMap[sentiment.label] || 'text-slate-300'}`}>
              {sentiment.label}
            </p>
            <p className="text-[10px] text-slate-500">
              Confidence: {Math.round(sentiment.confidence * 100)}%
            </p>
          </div>
        </div>
      </div>

      {/* Bar Chart */}
      <div className="space-y-2.5">
        {bars.map((bar) => (
          <div key={bar.label} className="space-y-1">
            <div className="flex items-center justify-between">
              <span className="text-xs text-slate-400">{bar.label}</span>
              <span className="text-xs font-mono text-slate-300">
                {Math.round(bar.value * 100)}%
              </span>
            </div>
            <div className="h-2 bg-slate-800 rounded-full overflow-hidden">
              <div
                className={`h-full rounded-full bg-gradient-to-r ${bar.color} transition-all duration-700 ease-out`}
                style={{ width: `${bar.value * 100}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ══════════════════════════════════════
// Text Diff Display
// ══════════════════════════════════════

function TextDiff({
  original,
  preprocessed,
}: {
  original: string;
  preprocessed: string;
}) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      <div>
        <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-2">
          Original Text
        </p>
        <div className="p-3 rounded-lg bg-slate-900/50 border border-slate-800/50 text-sm text-slate-300 leading-relaxed whitespace-pre-wrap max-h-40 overflow-y-auto">
          {original}
        </div>
      </div>
      <div>
        <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-2">
          Preprocessed Text
        </p>
        <div className="p-3 rounded-lg bg-indigo-500/5 border border-indigo-500/10 text-sm text-slate-300 leading-relaxed whitespace-pre-wrap max-h-40 overflow-y-auto">
          {preprocessed}
        </div>
      </div>
    </div>
  );
}

// ══════════════════════════════════════
// Main Analysis Page
// ══════════════════════════════════════

export default function AnalysisPage() {
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState<string>('');
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async () => {
    if (!text.trim()) return;
    setLoading(true);
    setResult(null);
    setError(null);
    setStatus('Submitting...');

    try {
      const { document_id } = await submitAnalysis({ text });
      setStatus('Processing...');

      const analysisResult = await pollAnalysisResult(
        document_id,
        (intermediate) => {
          setStatus(`Status: ${intermediate.status}`);
        }
      );

      if (analysisResult.status === 'failed') {
        setError(analysisResult.error || 'Analysis failed');
      } else {
        setResult(analysisResult);
      }
      setStatus('');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'An error occurred');
      setStatus('');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-6xl space-y-6">
      {/* Input Section */}
      <div className="glass-card rounded-xl p-6 animate-slide-up">
        <div className="flex items-center gap-2 mb-4">
          <span className="text-lg">🔬</span>
          <h3 className="font-semibold text-slate-100">Text Analysis</h3>
          <span className="text-xs text-slate-500">
            Submit text for attribute extraction and sentiment analysis
          </span>
        </div>

        <div className="space-y-4">
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Enter or paste text to analyze...&#10;&#10;Example: 이 제품은 정말 훌륭합니다. 디자인이 세련되고 성능도 뛰어납니다."
            className="input-glass resize-none text-sm leading-relaxed"
            rows={6}
          />

          <div className="flex items-center gap-3">
            <button
              onClick={handleSubmit}
              disabled={loading || !text.trim()}
              className="btn-primary text-sm flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? (
                <>
                  <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  {status || 'Processing...'}
                </>
              ) : (
                <>🚀 Run Analysis</>
              )}
            </button>
            <button
              onClick={() => { setText(''); setResult(null); setError(null); }}
              className="btn-ghost text-sm"
            >
              Clear
            </button>

            {text.length > 0 && (
              <span className="text-xs text-slate-500 ml-auto">
                {text.length} characters
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 animate-scale-in">
          <div className="flex items-center gap-2">
            <span className="text-rose-400">⚠</span>
            <p className="text-sm text-rose-300">{error}</p>
          </div>
        </div>
      )}

      {/* Results */}
      {result && result.status === 'completed' && (
        <div className="space-y-6 animate-fade-in">
          {/* Processing Time Banner */}
          <div className="flex items-center gap-3 p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/20">
            <span className="text-emerald-400">✓</span>
            <span className="text-sm text-emerald-300 font-medium">Analysis Complete</span>
            <span className="text-xs text-slate-500">·</span>
            <span className="text-xs text-slate-400 font-mono">
              {result.processing_time_ms}ms
            </span>
            <span className="text-xs text-slate-500">·</span>
            <span className="text-xs text-slate-400">
              {result.tokens?.length || 0} tokens · {result.attributes?.length || 0} attributes
            </span>
          </div>

          {/* Text Diff */}
          <div className="glass-card rounded-xl p-5 animate-slide-up stagger-1">
            <div className="flex items-center gap-2 mb-4">
              <span>📝</span>
              <h4 className="text-sm font-semibold text-slate-200">Text Processing</h4>
            </div>
            <TextDiff
              original={result.original_text}
              preprocessed={result.preprocessed_text}
            />
          </div>

          {/* Tokens */}
          {result.tokens && result.tokens.length > 0 && (
            <div className="glass-card rounded-xl p-5 animate-slide-up stagger-2">
              <div className="flex items-center gap-2 mb-4">
                <span>🏷️</span>
                <h4 className="text-sm font-semibold text-slate-200">Tokens</h4>
                <span className="text-xs text-slate-500 ml-1">
                  ({result.tokens.length} tokens)
                </span>
              </div>
              {/* POS Legend */}
              <div className="flex flex-wrap gap-2 mb-3">
                {[
                  { pos: 'NOUN', color: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/20' },
                  { pos: 'VERB', color: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/20' },
                  { pos: 'ADJ', color: 'bg-amber-500/15 text-amber-300 border-amber-500/20' },
                  { pos: 'ADV', color: 'bg-sky-500/15 text-sky-300 border-sky-500/20' },
                  { pos: 'PROPN', color: 'bg-violet-500/15 text-violet-300 border-violet-500/20' },
                ].map((item) => (
                  <span
                    key={item.pos}
                    className={`text-[10px] px-1.5 py-0.5 rounded border ${item.color}`}
                  >
                    {item.pos}
                  </span>
                ))}
                <span className="text-[10px] text-slate-600 self-center ml-1">
                  (dimmed = stop word)
                </span>
              </div>
              <TokenChipList tokens={result.tokens} />
            </div>
          )}

          {/* Results Grid: Attributes + Sentiment */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Attributes Table */}
            <div className="lg:col-span-2 glass-card rounded-xl p-5 animate-slide-up stagger-3">
              <div className="flex items-center gap-2 mb-4">
                <span>📊</span>
                <h4 className="text-sm font-semibold text-slate-200">Detected Attributes</h4>
                <span className="text-xs text-slate-500 ml-1">
                  ({result.attributes?.length || 0})
                </span>
              </div>
              <AttributeTable attributes={result.attributes || []} />
            </div>

            {/* Sentiment */}
            <div className="glass-card rounded-xl p-5 animate-slide-up stagger-4">
              <div className="flex items-center gap-2 mb-4">
                <span>💬</span>
                <h4 className="text-sm font-semibold text-slate-200">Sentiment Analysis</h4>
              </div>
              <SentimentDisplay sentiment={result.sentiment} />
            </div>
          </div>
        </div>
      )}

      {/* Empty State when no result */}
      {!loading && !result && !error && (
        <div className="glass-card rounded-xl p-12 text-center animate-slide-up stagger-1">
          <span className="text-5xl block mb-4">🔬</span>
          <p className="text-slate-400 text-sm">Enter text above and click &ldquo;Run Analysis&rdquo;</p>
          <p className="text-xs text-slate-600 mt-2">
            The system will tokenize, extract attributes, and analyze sentiment
          </p>
        </div>
      )}
    </div>
  );
}
