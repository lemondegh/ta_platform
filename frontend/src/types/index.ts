/* ─── TypeScript Types for AGV Text Analysis System ─── */

// ══════════════════════════════════════
// Dictionary Types
// ══════════════════════════════════════

export interface Category {
  id: number;
  name: string;
  parent_id: number | null;
  sort_order: number;
  children?: Category[];
  term_count?: number;
}

export interface CategoryCreateRequest {
  name: string;
  parent_id: number | null;
  sort_order: number;
}

export interface CategoryUpdateRequest {
  name?: string;
  parent_id?: number | null;
  sort_order?: number;
}

export interface Term {
  id: number;
  category_id: number;
  primary_term: string;
  synonyms: string[];
  weight: number;
  is_active: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface TermCreateRequest {
  category_id: number;
  primary_term: string;
  synonyms: string[];
  weight: number;
  is_active: boolean;
}

export interface TermUpdateRequest {
  category_id?: number;
  primary_term?: string;
  synonyms?: string[];
  weight?: number;
  is_active?: boolean;
}

// ══════════════════════════════════════
// Analysis Types
// ══════════════════════════════════════

export interface AnalysisSubmitRequest {
  text: string;
}

export interface AnalysisSubmitResponse {
  document_id: string;
  status: string;
}

export interface TokenInfo {
  text: string;
  pos: string;
  lemma: string;
  is_stop: boolean;
}

export interface AttributeInfo {
  attribute: string;
  score: number;
  category: string;
  matched_terms: string[];
}

export interface SentimentResult {
  label: string;
  score: number;
  confidence: number;
  positive: number;
  negative: number;
  neutral: number;
}

export interface AnalysisResult {
  document_id: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  original_text: string;
  preprocessed_text: string;
  tokens: TokenInfo[];
  attributes: AttributeInfo[];
  sentiment: SentimentResult;
  processing_time_ms: number;
  created_at: string;
  error?: string;
}

export interface AnalysisHistoryItem {
  document_id: string;
  status: string;
  raw_text_preview?: string;
  original_text?: string;
  created_at: string;
  processing_time_ms?: number;
  attribute_count?: number;
  sentiment_label?: string | null;
}

// ══════════════════════════════════════
// API Response Types
// ══════════════════════════════════════

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ApiError {
  detail: string;
  status_code: number;
}

export interface SyncResponse {
  status: string;
  message: string;
  synced_terms: number;
  synced_categories: number;
}

export interface CsvUploadResponse {
  status: string;
  message: string;
  imported_terms: number;
  skipped_terms: number;
  errors: string[];
}
