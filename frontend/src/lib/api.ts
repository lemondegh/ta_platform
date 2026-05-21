import type {
  Category,
  CategoryCreateRequest,
  CategoryUpdateRequest,
  Term,
  TermCreateRequest,
  TermUpdateRequest,
  AnalysisSubmitRequest,
  AnalysisSubmitResponse,
  AnalysisResult,
  AnalysisHistoryItem,
  PaginatedResponse,
  SyncResponse,
  CsvUploadResponse,
} from '@/types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// ══════════════════════════════════════
// Generic Fetch Wrapper
// ══════════════════════════════════════

async function apiFetch<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const res = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  });

  if (!res.ok) {
    const errorBody = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorBody.detail || `API Error: ${res.status}`);
  }

  return res.json();
}

// ══════════════════════════════════════
// Dictionary — Categories
// ══════════════════════════════════════

export async function getCategories(): Promise<Category[]> {
  return apiFetch<Category[]>('/api/v1/dictionary/categories');
}

export async function createCategory(data: CategoryCreateRequest): Promise<Category> {
  return apiFetch<Category>('/api/v1/dictionary/categories', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function updateCategory(
  id: number,
  data: CategoryUpdateRequest
): Promise<Category> {
  return apiFetch<Category>(`/api/v1/dictionary/categories/${id}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}

export async function deleteCategory(id: number): Promise<void> {
  await apiFetch<void>(`/api/v1/dictionary/categories/${id}`, {
    method: 'DELETE',
  });
}

// ══════════════════════════════════════
// Dictionary — Terms
// ══════════════════════════════════════

export async function getTerms(params: {
  category_id?: number;
  search?: string;
  page?: number;
  page_size?: number;
}): Promise<PaginatedResponse<Term>> {
  const query = new URLSearchParams();
  if (params.category_id) query.set('category_id', String(params.category_id));
  if (params.search) query.set('search', params.search);
  if (params.page) query.set('page', String(params.page));
  if (params.page_size) query.set('page_size', String(params.page_size));
  return apiFetch<PaginatedResponse<Term>>(
    `/api/v1/dictionary/terms?${query.toString()}`
  );
}

export async function createTerm(data: TermCreateRequest): Promise<Term> {
  return apiFetch<Term>('/api/v1/dictionary/terms', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function updateTerm(id: number, data: TermUpdateRequest): Promise<Term> {
  return apiFetch<Term>(`/api/v1/dictionary/terms/${id}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}

export async function deleteTerm(id: number): Promise<void> {
  await apiFetch<void>(`/api/v1/dictionary/terms/${id}`, {
    method: 'DELETE',
  });
}

export async function uploadCsv(file: File): Promise<CsvUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);
  const url = `${API_BASE}/api/v1/dictionary/upload-csv`;
  const res = await fetch(url, {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) {
    const errorBody = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorBody.detail || `Upload Error: ${res.status}`);
  }
  return res.json();
}

export async function syncDictionary(): Promise<SyncResponse> {
  return apiFetch<SyncResponse>('/api/v1/dictionary/sync', {
    method: 'POST',
  });
}

// ══════════════════════════════════════
// Analysis
// ══════════════════════════════════════

export async function submitAnalysis(
  data: AnalysisSubmitRequest
): Promise<AnalysisSubmitResponse> {
  return apiFetch<AnalysisSubmitResponse>('/api/v1/analyze/submit', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function getAnalysisResult(
  documentId: string
): Promise<AnalysisResult> {
  return apiFetch<AnalysisResult>(`/api/v1/analyze/result/${documentId}`);
}

export async function getAnalysisHistory(params: {
  page?: number;
  page_size?: number;
}): Promise<PaginatedResponse<AnalysisHistoryItem>> {
  const query = new URLSearchParams();
  if (params.page) query.set('page', String(params.page));
  if (params.page_size) query.set('page_size', String(params.page_size));
  return apiFetch<PaginatedResponse<AnalysisHistoryItem>>(
    `/api/v1/analyze/history?${query.toString()}`
  );
}

/**
 * Poll analysis result until status is 'completed' or 'failed'
 */
export async function pollAnalysisResult(
  documentId: string,
  onProgress?: (result: AnalysisResult) => void,
  maxAttempts = 60,
  intervalMs = 1000
): Promise<AnalysisResult> {
  for (let i = 0; i < maxAttempts; i++) {
    const result = await getAnalysisResult(documentId);
    onProgress?.(result);

    if (result.status === 'completed' || result.status === 'failed') {
      return result;
    }

    await new Promise((resolve) => setTimeout(resolve, intervalMs));
  }

  throw new Error('Analysis polling timed out');
}
