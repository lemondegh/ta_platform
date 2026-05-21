'use client';

import { useEffect, useState, useCallback, useRef } from 'react';
import {
  getCategories,
  createCategory,
  updateCategory,
  deleteCategory,
  getTerms,
  createTerm,
  updateTerm,
  deleteTerm,
  uploadCsv,
  syncDictionary,
} from '@/lib/api';
import type {
  Category,
  Term,
  TermCreateRequest,
  PaginatedResponse,
  SyncResponse,
  CsvUploadResponse,
} from '@/types';

// ══════════════════════════════════════
// Category Tree Component
// ══════════════════════════════════════

function CategoryTree({
  categories,
  selectedId,
  onSelect,
  onRefresh,
}: {
  categories: Category[];
  selectedId: number | null;
  onSelect: (id: number | null) => void;
  onRefresh: () => void;
}) {
  const [expandedIds, setExpandedIds] = useState<Set<number>>(new Set());
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState('');
  const [showCreate, setShowCreate] = useState(false);
  const [newCategoryName, setNewCategoryName] = useState('');
  const [createParentId, setCreateParentId] = useState<number | null>(null);

  const toggleExpand = (id: number) => {
    setExpandedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const handleCreateCategory = async () => {
    if (!newCategoryName.trim()) return;
    try {
      await createCategory({
        name: newCategoryName.trim(),
        parent_id: createParentId,
        sort_order: 0,
      });
      setNewCategoryName('');
      setShowCreate(false);
      setCreateParentId(null);
      onRefresh();
    } catch (e) {
      console.error('Failed to create category:', e);
    }
  };

  const handleUpdateCategory = async (id: number) => {
    if (!editName.trim()) return;
    try {
      await updateCategory(id, { name: editName.trim() });
      setEditingId(null);
      setEditName('');
      onRefresh();
    } catch (e) {
      console.error('Failed to update category:', e);
    }
  };

  const handleDeleteCategory = async (id: number) => {
    if (!confirm('Delete this category and all its terms?')) return;
    try {
      await deleteCategory(id);
      if (selectedId === id) onSelect(null);
      onRefresh();
    } catch (e) {
      console.error('Failed to delete category:', e);
    }
  };

  const renderNode = (cat: Category, depth: number = 0) => {
    const hasChildren = cat.children && cat.children.length > 0;
    const isExpanded = expandedIds.has(cat.id);
    const isSelected = selectedId === cat.id;
    const isEditing = editingId === cat.id;

    return (
      <div key={cat.id}>
        <div
          className={`
            group flex items-center gap-2 py-1.5 px-2 rounded-md cursor-pointer
            transition-all duration-150
            ${isSelected ? 'bg-indigo-500/15 text-indigo-300' : 'text-slate-400 hover:bg-slate-800/50 hover:text-slate-200'}
          `}
          style={{ paddingLeft: `${depth * 16 + 8}px` }}
          onClick={() => onSelect(cat.id)}
        >
          {/* Expand Toggle */}
          <button
            onClick={(e) => {
              e.stopPropagation();
              toggleExpand(cat.id);
            }}
            className="w-4 h-4 flex items-center justify-center text-[10px] text-slate-500 hover:text-slate-300 transition-colors"
          >
            {hasChildren ? (isExpanded ? '▼' : '▶') : '·'}
          </button>

          {/* Icon */}
          <span className="text-xs">📁</span>

          {/* Name or Edit Input */}
          {isEditing ? (
            <input
              autoFocus
              value={editName}
              onChange={(e) => setEditName(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') handleUpdateCategory(cat.id);
                if (e.key === 'Escape') setEditingId(null);
              }}
              onBlur={() => handleUpdateCategory(cat.id)}
              onClick={(e) => e.stopPropagation()}
              className="input-glass text-xs py-0.5 px-1.5 flex-1"
            />
          ) : (
            <span className="text-sm flex-1 truncate">{cat.name}</span>
          )}

          {/* Term Count Badge */}
          {cat.term_count !== undefined && cat.term_count > 0 && (
            <span className="text-[10px] text-slate-600 bg-slate-800 px-1.5 py-0.5 rounded-full">
              {cat.term_count}
            </span>
          )}

          {/* Action Buttons */}
          <div className="hidden group-hover:flex items-center gap-0.5">
            <button
              onClick={(e) => {
                e.stopPropagation();
                setShowCreate(true);
                setCreateParentId(cat.id);
              }}
              className="p-1 text-[10px] text-slate-500 hover:text-indigo-400 transition-colors"
              title="Add subcategory"
            >
              ＋
            </button>
            <button
              onClick={(e) => {
                e.stopPropagation();
                setEditingId(cat.id);
                setEditName(cat.name);
              }}
              className="p-1 text-[10px] text-slate-500 hover:text-amber-400 transition-colors"
              title="Edit"
            >
              ✎
            </button>
            <button
              onClick={(e) => {
                e.stopPropagation();
                handleDeleteCategory(cat.id);
              }}
              className="p-1 text-[10px] text-slate-500 hover:text-rose-400 transition-colors"
              title="Delete"
            >
              ✕
            </button>
          </div>
        </div>

        {/* Children */}
        {hasChildren && isExpanded && (
          <div className="animate-slide-down">
            {cat.children!.map((child) => renderNode(child, depth + 1))}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="space-y-2">
      {/* Header */}
      <div className="flex items-center justify-between px-2 mb-2">
        <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-[0.15em]">
          Categories
        </p>
        <button
          onClick={() => {
            setShowCreate(true);
            setCreateParentId(null);
          }}
          className="text-xs text-indigo-400 hover:text-indigo-300 transition-colors"
        >
          + New
        </button>
      </div>

      {/* All Categories */}
      <button
        onClick={() => onSelect(null)}
        className={`w-full flex items-center gap-2 py-1.5 px-3 rounded-md text-sm transition-all duration-150 ${
          selectedId === null
            ? 'bg-indigo-500/15 text-indigo-300'
            : 'text-slate-400 hover:bg-slate-800/50 hover:text-slate-200'
        }`}
      >
        <span className="text-xs">📋</span>
        All Terms
      </button>

      {/* Category Nodes */}
      {categories.map((cat) => renderNode(cat))}

      {/* Create Form */}
      {showCreate && (
        <div className="mx-2 mt-2 p-2 rounded-lg bg-slate-800/50 border border-slate-700/50 animate-scale-in">
          <p className="text-[10px] text-slate-500 mb-1.5">
            {createParentId ? 'New Subcategory' : 'New Category'}
          </p>
          <div className="flex gap-1.5">
            <input
              autoFocus
              value={newCategoryName}
              onChange={(e) => setNewCategoryName(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') handleCreateCategory();
                if (e.key === 'Escape') setShowCreate(false);
              }}
              placeholder="Category name..."
              className="input-glass text-xs py-1 flex-1"
            />
            <button
              onClick={handleCreateCategory}
              className="btn-primary text-xs py-1 px-2.5"
            >
              Add
            </button>
            <button
              onClick={() => setShowCreate(false)}
              className="btn-ghost text-xs py-1 px-2"
            >
              ✕
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

// ══════════════════════════════════════
// Term Editor Modal
// ══════════════════════════════════════

function TermEditorModal({
  term,
  categories,
  onSave,
  onClose,
}: {
  term: Partial<Term> | null;
  categories: Category[];
  onSave: (data: TermCreateRequest) => void;
  onClose: () => void;
}) {
  const [primaryTerm, setPrimaryTerm] = useState(term?.primary_term || '');
  const [synonyms, setSynonyms] = useState<string[]>(term?.synonyms || []);
  const [synonymInput, setSynonymInput] = useState('');
  const [weight, setWeight] = useState(term?.weight ?? 1.0);
  const [isActive, setIsActive] = useState(term?.is_active ?? true);
  const [categoryId, setCategoryId] = useState(term?.category_id || 0);

  const flattenCategories = (cats: Category[], depth = 0): { id: number; name: string; depth: number }[] => {
    const result: { id: number; name: string; depth: number }[] = [];
    cats.forEach((c) => {
      result.push({ id: c.id, name: c.name, depth });
      if (c.children) result.push(...flattenCategories(c.children, depth + 1));
    });
    return result;
  };

  const addSynonym = () => {
    const val = synonymInput.trim();
    if (val && !synonyms.includes(val)) {
      setSynonyms([...synonyms, val]);
      setSynonymInput('');
    }
  };

  const removeSynonym = (s: string) => {
    setSynonyms(synonyms.filter((x) => x !== s));
  };

  const handleSave = () => {
    if (!primaryTerm.trim() || !categoryId) return;
    onSave({
      category_id: categoryId,
      primary_term: primaryTerm.trim(),
      synonyms,
      weight,
      is_active: isActive,
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={onClose}
      />

      {/* Modal */}
      <div className="relative glass-strong rounded-2xl w-full max-w-lg p-6 animate-scale-in shadow-2xl">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-lg font-semibold text-slate-100">
            {term?.id ? 'Edit Term' : 'Add Term'}
          </h3>
          <button
            onClick={onClose}
            className="btn-ghost p-1 text-slate-400 hover:text-slate-200"
          >
            ✕
          </button>
        </div>

        <div className="space-y-5">
          {/* Category Select */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">
              Category
            </label>
            <select
              value={categoryId}
              onChange={(e) => setCategoryId(Number(e.target.value))}
              className="input-glass text-sm"
            >
              <option value={0}>Select category...</option>
              {flattenCategories(categories).map((c) => (
                <option key={c.id} value={c.id}>
                  {'　'.repeat(c.depth)}{c.name}
                </option>
              ))}
            </select>
          </div>

          {/* Primary Term */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">
              Primary Term
            </label>
            <input
              value={primaryTerm}
              onChange={(e) => setPrimaryTerm(e.target.value)}
              placeholder="Enter primary term..."
              className="input-glass text-sm"
            />
          </div>

          {/* Synonyms */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">
              Synonyms
            </label>
            <div className="flex gap-2 mb-2">
              <input
                value={synonymInput}
                onChange={(e) => setSynonymInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    addSynonym();
                  }
                }}
                placeholder="Type synonym and press Enter..."
                className="input-glass text-sm flex-1"
              />
              <button onClick={addSynonym} className="btn-secondary text-sm px-3">
                Add
              </button>
            </div>
            <div className="flex flex-wrap gap-1.5 min-h-[32px]">
              {synonyms.map((s) => (
                <span key={s} className="tag group">
                  {s}
                  <button
                    onClick={() => removeSynonym(s)}
                    className="ml-0.5 text-indigo-400/60 hover:text-rose-400 transition-colors"
                  >
                    ×
                  </button>
                </span>
              ))}
              {synonyms.length === 0 && (
                <span className="text-xs text-slate-600 italic">No synonyms added</span>
              )}
            </div>
          </div>

          {/* Weight Slider */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">
              Weight: <span className="text-indigo-400 font-mono">{weight.toFixed(2)}</span>
            </label>
            <input
              type="range"
              min={0}
              max={2}
              step={0.05}
              value={weight}
              onChange={(e) => setWeight(Number(e.target.value))}
              className="w-full h-1.5 rounded-full appearance-none cursor-pointer
                [&::-webkit-slider-runnable-track]:rounded-full [&::-webkit-slider-runnable-track]:h-1.5
                [&::-webkit-slider-runnable-track]:bg-gradient-to-r [&::-webkit-slider-runnable-track]:from-slate-700 [&::-webkit-slider-runnable-track]:to-indigo-500
                [&::-webkit-slider-thumb]:appearance-none [&::-webkit-slider-thumb]:w-4 [&::-webkit-slider-thumb]:h-4
                [&::-webkit-slider-thumb]:rounded-full [&::-webkit-slider-thumb]:bg-indigo-400 [&::-webkit-slider-thumb]:-mt-[5px]
                [&::-webkit-slider-thumb]:shadow-lg [&::-webkit-slider-thumb]:shadow-indigo-500/30
                [&::-webkit-slider-thumb]:border-2 [&::-webkit-slider-thumb]:border-indigo-300"
            />
            <div className="flex justify-between text-[10px] text-slate-600 mt-1">
              <span>0.00</span>
              <span>1.00</span>
              <span>2.00</span>
            </div>
          </div>

          {/* Active Toggle */}
          <div className="flex items-center justify-between">
            <label className="text-xs font-medium text-slate-400">Active</label>
            <button
              onClick={() => setIsActive(!isActive)}
              className={`relative w-11 h-6 rounded-full transition-colors duration-200 ${
                isActive ? 'bg-indigo-500' : 'bg-slate-700'
              }`}
            >
              <div
                className={`absolute top-0.5 left-0.5 w-5 h-5 rounded-full bg-white shadow-md transition-transform duration-200 ${
                  isActive ? 'translate-x-5' : 'translate-x-0'
                }`}
              />
            </button>
          </div>
        </div>

        {/* Footer Buttons */}
        <div className="flex justify-end gap-2 mt-6 pt-4 border-t border-slate-700/50">
          <button onClick={onClose} className="btn-secondary text-sm">
            Cancel
          </button>
          <button
            onClick={handleSave}
            disabled={!primaryTerm.trim() || !categoryId}
            className="btn-primary text-sm disabled:opacity-50"
          >
            {term?.id ? 'Update Term' : 'Create Term'}
          </button>
        </div>
      </div>
    </div>
  );
}

// ══════════════════════════════════════
// CSV Upload Modal
// ══════════════════════════════════════

function CsvUploadModal({
  onClose,
  onSuccess,
}: {
  onClose: () => void;
  onSuccess: () => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState<CsvUploadResponse | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile && droppedFile.name.endsWith('.csv')) {
      setFile(droppedFile);
    }
  };

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true);
    try {
      const res = await uploadCsv(file);
      setResult(res);
      onSuccess();
    } catch (e) {
      console.error('Upload failed:', e);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose} />
      <div className="relative glass-strong rounded-2xl w-full max-w-md p-6 animate-scale-in shadow-2xl">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-slate-100">📁 Upload CSV</h3>
          <button onClick={onClose} className="btn-ghost p-1 text-slate-400">✕</button>
        </div>

        {/* Drop Zone */}
        <div
          className={`border-2 border-dashed rounded-xl p-8 text-center transition-all duration-200 ${
            dragActive
              ? 'border-indigo-400 bg-indigo-500/10'
              : 'border-slate-700 hover:border-slate-600'
          }`}
          onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
          onDragLeave={() => setDragActive(false)}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv"
            className="hidden"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />
          <span className="text-3xl block mb-2">📄</span>
          {file ? (
            <p className="text-sm text-slate-200">{file.name}</p>
          ) : (
            <>
              <p className="text-sm text-slate-400">
                Drag & drop a CSV file here
              </p>
              <p className="text-xs text-slate-600 mt-1">or click to browse</p>
            </>
          )}
        </div>

        {/* Upload Result */}
        {result && (
          <div className="mt-4 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20 animate-scale-in">
            <p className="text-sm text-emerald-400 font-medium">✓ Upload Complete</p>
            <p className="text-xs text-slate-400 mt-1">
              Imported: {result.imported_terms} · Skipped: {result.skipped_terms}
            </p>
            {result.errors.length > 0 && (
              <p className="text-xs text-rose-400 mt-1">
                Errors: {result.errors.slice(0, 3).join(', ')}
              </p>
            )}
          </div>
        )}

        <div className="flex justify-end gap-2 mt-4">
          <button onClick={onClose} className="btn-secondary text-sm">Close</button>
          <button
            onClick={handleUpload}
            disabled={!file || uploading}
            className="btn-primary text-sm disabled:opacity-50 flex items-center gap-2"
          >
            {uploading ? (
              <>
                <span className="w-3 h-3 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Uploading...
              </>
            ) : (
              '⬆ Upload'
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

// ══════════════════════════════════════
// Main Dictionary Page
// ══════════════════════════════════════

export default function DictionaryPage() {
  const [categories, setCategories] = useState<Category[]>([]);
  const [selectedCategoryId, setSelectedCategoryId] = useState<number | null>(null);
  const [termsData, setTermsData] = useState<PaginatedResponse<Term> | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [loading, setLoading] = useState(true);

  // Modals
  const [editingTerm, setEditingTerm] = useState<Partial<Term> | null | 'new'>(null);
  const [showCsvUpload, setShowCsvUpload] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [syncResult, setSyncResult] = useState<SyncResponse | null>(null);

  const PAGE_SIZE = 20;

  const loadCategories = useCallback(async () => {
    try {
      const cats = await getCategories();
      setCategories(cats);
    } catch {
      // Demo fallback
    }
  }, []);

  const loadTerms = useCallback(async () => {
    setLoading(true);
    try {
      const data = await getTerms({
        category_id: selectedCategoryId || undefined,
        search: searchQuery || undefined,
        page: currentPage,
        page_size: PAGE_SIZE,
      });
      setTermsData(data);
    } catch {
      // Demo fallback
    } finally {
      setLoading(false);
    }
  }, [selectedCategoryId, searchQuery, currentPage]);

  useEffect(() => {
    loadCategories();
  }, [loadCategories]);

  useEffect(() => {
    loadTerms();
  }, [loadTerms]);

  const handleSaveTerm = async (data: TermCreateRequest) => {
    try {
      if (editingTerm && typeof editingTerm === 'object' && editingTerm.id) {
        await updateTerm(editingTerm.id, data);
      } else {
        await createTerm(data);
      }
      setEditingTerm(null);
      loadTerms();
    } catch (e) {
      console.error('Failed to save term:', e);
    }
  };

  const handleDeleteTerm = async (id: number) => {
    if (!confirm('Delete this term?')) return;
    try {
      await deleteTerm(id);
      loadTerms();
    } catch (e) {
      console.error('Failed to delete term:', e);
    }
  };

  const handleSync = async () => {
    setSyncing(true);
    setSyncResult(null);
    try {
      const res = await syncDictionary();
      setSyncResult(res);
      setTimeout(() => setSyncResult(null), 5000);
    } catch {
      // Silently handle
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className="flex gap-6 h-[calc(100vh-8rem)]">
      {/* Left Panel: Category Tree */}
      <div className="w-64 shrink-0 glass-card rounded-xl p-4 overflow-y-auto animate-slide-up">
        <CategoryTree
          categories={categories}
          selectedId={selectedCategoryId}
          onSelect={(id) => {
            setSelectedCategoryId(id);
            setCurrentPage(1);
          }}
          onRefresh={loadCategories}
        />
      </div>

      {/* Main Panel: Terms Table */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Action Bar */}
        <div className="flex items-center gap-3 mb-4 animate-slide-up stagger-1">
          {/* Search */}
          <div className="relative flex-1 max-w-sm">
            <span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500 text-sm">🔍</span>
            <input
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setCurrentPage(1);
              }}
              placeholder="Search terms..."
              className="input-glass pl-9 text-sm"
            />
          </div>

          <div className="flex items-center gap-2 ml-auto">
            {/* CSV Upload */}
            <button
              onClick={() => setShowCsvUpload(true)}
              className="btn-secondary text-sm flex items-center gap-1.5"
            >
              📁 CSV Upload
            </button>

            {/* Sync Button */}
            <button
              onClick={handleSync}
              disabled={syncing}
              className="btn-secondary text-sm flex items-center gap-1.5 relative"
            >
              {syncing ? (
                <>
                  <span className="w-3.5 h-3.5 border-2 border-indigo-400/30 border-t-indigo-400 rounded-full animate-spin" />
                  Syncing...
                </>
              ) : (
                <>🔄 Sync</>
              )}
            </button>

            {/* Add Term */}
            <button
              onClick={() => setEditingTerm('new')}
              className="btn-primary text-sm flex items-center gap-1.5"
            >
              ＋ Add Term
            </button>
          </div>
        </div>

        {/* Sync Result Toast */}
        {syncResult && (
          <div className="mb-3 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20 animate-slide-down flex items-center gap-2">
            <span className="text-emerald-400">✓</span>
            <span className="text-sm text-emerald-300">{syncResult.message}</span>
            <span className="text-xs text-slate-500 ml-auto">
              {syncResult.synced_terms} terms · {syncResult.synced_categories} categories
            </span>
          </div>
        )}

        {/* Table */}
        <div className="flex-1 glass-card rounded-xl overflow-hidden animate-slide-up stagger-2">
          <div className="overflow-x-auto h-full">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-700/50 bg-slate-800/10 dark:bg-slate-800/20">
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider">
                    Primary Term
                  </th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider">
                    Synonyms
                  </th>
                  <th className="text-center py-3 px-4 text-xs font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider w-24">
                    Weight
                  </th>
                  <th className="text-center py-3 px-4 text-xs font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider w-20">
                    Active
                  </th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider w-28">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  // Skeleton loading
                  Array.from({ length: 5 }).map((_, i) => (
                    <tr key={i} className="border-b border-slate-800/50">
                      <td className="py-3 px-4"><div className="h-4 w-32 rounded shimmer" /></td>
                      <td className="py-3 px-4"><div className="h-4 w-48 rounded shimmer" /></td>
                      <td className="py-3 px-4"><div className="h-4 w-12 rounded shimmer mx-auto" /></td>
                      <td className="py-3 px-4"><div className="h-4 w-10 rounded shimmer mx-auto" /></td>
                      <td className="py-3 px-4"><div className="h-4 w-16 rounded shimmer ml-auto" /></td>
                    </tr>
                  ))
                ) : termsData && termsData.items.length > 0 ? (
                  termsData.items.map((term) => (
                    <tr
                      key={term.id}
                      className="border-b border-slate-800/30 hover:bg-slate-800/10 dark:hover:bg-slate-800/30 transition-colors group"
                    >
                      <td className="py-3 px-4">
                        <span className="text-slate-200 font-medium">{term.primary_term}</span>
                      </td>
                      <td className="py-3 px-4">
                        <div className="flex flex-wrap gap-1">
                          {term.synonyms.slice(0, 4).map((s) => (
                            <span key={s} className="tag text-[10px]">{s}</span>
                          ))}
                          {term.synonyms.length > 4 && (
                            <span className="tag text-[10px] bg-slate-800/40 text-slate-500 dark:bg-slate-700/50 dark:text-slate-400 border-slate-700">
                              +{term.synonyms.length - 4}
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="py-3 px-4 text-center">
                        <span className="font-mono text-xs text-indigo-600 dark:text-indigo-400">{term.weight.toFixed(2)}</span>
                      </td>
                      <td className="py-3 px-4 text-center">
                        <div
                          className={`w-2.5 h-2.5 rounded-full mx-auto ${
                            term.is_active ? 'bg-emerald-400' : 'bg-slate-600'
                          }`}
                        />
                      </td>
                      <td className="py-3 px-4 text-right">
                        <div className="flex items-center justify-end gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                          <button
                            onClick={() => setEditingTerm(term)}
                            className="btn-ghost text-xs py-1 px-2 text-slate-400 hover:text-amber-400"
                          >
                            ✎ Edit
                          </button>
                          <button
                            onClick={() => handleDeleteTerm(term.id)}
                            className="btn-ghost text-xs py-1 px-2 text-slate-400 hover:text-rose-400"
                          >
                            ✕ Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={5} className="py-16 text-center">
                      <span className="text-3xl block mb-2">📝</span>
                      <p className="text-sm text-slate-500">No terms found</p>
                      <p className="text-xs text-slate-600 mt-1">
                        Create a new term or adjust your search filters
                      </p>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Pagination */}
        {termsData && termsData.total_pages > 1 && (
          <div className="flex items-center justify-between mt-4 animate-slide-up stagger-3">
            <p className="text-xs text-slate-500">
              Showing {(currentPage - 1) * PAGE_SIZE + 1}–
              {Math.min(currentPage * PAGE_SIZE, termsData.total)} of {termsData.total}
            </p>
            <div className="flex items-center gap-1">
              <button
                onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
                disabled={currentPage === 1}
                className="btn-ghost text-xs py-1 px-2 disabled:opacity-30"
              >
                ← Prev
              </button>
              {Array.from({ length: Math.min(5, termsData.total_pages) }, (_, i) => {
                const page = i + 1;
                return (
                  <button
                    key={page}
                    onClick={() => setCurrentPage(page)}
                    className={`w-7 h-7 rounded text-xs font-medium transition-colors ${
                      currentPage === page
                        ? 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30'
                        : 'text-slate-500 hover:text-slate-300 hover:bg-slate-800/50'
                    }`}
                  >
                    {page}
                  </button>
                );
              })}
              <button
                onClick={() => setCurrentPage(Math.min(termsData.total_pages, currentPage + 1))}
                disabled={currentPage === termsData.total_pages}
                className="btn-ghost text-xs py-1 px-2 disabled:opacity-30"
              >
                Next →
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Term Editor Modal */}
      {editingTerm !== null && (
        <TermEditorModal
          term={editingTerm === 'new' ? { category_id: selectedCategoryId || 0 } : editingTerm}
          categories={categories}
          onSave={handleSaveTerm}
          onClose={() => setEditingTerm(null)}
        />
      )}

      {/* CSV Upload Modal */}
      {showCsvUpload && (
        <CsvUploadModal
          onClose={() => setShowCsvUpload(false)}
          onSuccess={() => {
            loadTerms();
            loadCategories();
          }}
        />
      )}
    </div>
  );
}
