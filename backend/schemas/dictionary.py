"""
사전 관리 Pydantic 스키마
카테고리 트리 및 용어 CRUD의 요청/응답 직렬화를 담당합니다.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ─── 카테고리 스키마 ────────────────────────────────────────

class CategoryCreate(BaseModel):
    """카테고리 생성 요청"""
    name: str = Field(..., min_length=1, max_length=100)
    parent_id: Optional[int] = Field(default=None, description="상위 카테고리 ID")
    sort_order: int = Field(default=0)


class CategoryUpdate(BaseModel):
    """카테고리 수정 요청"""
    name: Optional[str] = Field(default=None, max_length=100)
    parent_id: Optional[int] = None
    sort_order: Optional[int] = None


class CategoryResponse(BaseModel):
    """카테고리 응답"""
    id: int
    name: str
    parent_id: Optional[int]
    sort_order: int
    children: list["CategoryResponse"] = []
    term_count: int = 0
    created_at: datetime

    class Config:
        from_attributes = True


# ─── 용어 스키마 ────────────────────────────────────────────

class TermCreate(BaseModel):
    """용어 생성 요청"""
    category_id: int
    primary_term: str = Field(..., min_length=1, max_length=200)
    synonyms: list[str] = Field(default_factory=list, description="동의어 목록")
    weight: float = Field(default=1.0, ge=0.0, le=5.0, description="중요도 가중치")
    is_active: bool = True


class TermUpdate(BaseModel):
    """용어 수정 요청"""
    category_id: Optional[int] = None
    primary_term: Optional[str] = Field(default=None, max_length=200)
    synonyms: Optional[list[str]] = None
    weight: Optional[float] = Field(default=None, ge=0.0, le=5.0)
    is_active: Optional[bool] = None


class TermResponse(BaseModel):
    """용어 응답"""
    id: int
    category_id: int
    category_name: Optional[str] = None
    primary_term: str
    synonyms: list[str]
    weight: float
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TermListResponse(BaseModel):
    """용어 목록 응답"""
    items: list[TermResponse]
    total: int
    page: int
    page_size: int
    total_pages: int = 1


# ─── CSV 업로드 스키마 ──────────────────────────────────────

class CsvUploadResult(BaseModel):
    """CSV 업로드 결과"""
    total_rows: int
    inserted: int
    updated: int
    skipped: int
    errors: list[str] = []
    # Frontend compatibility fields
    status: str = "success"
    message: str = "CSV 업로드가 완료되었습니다."
    imported_terms: int = 0
    skipped_terms: int = 0


# ─── 동기화 스키마 ──────────────────────────────────────────

class SyncResponse(BaseModel):
    """메모리 동기화 결과"""
    success: bool
    total_categories: int
    total_terms: int
    message: str = "사전 데이터가 분석 엔진 메모리에 동기화되었습니다."
    # Frontend compatibility fields
    status: str = "success"
    synced_terms: int = 0
    synced_categories: int = 0
