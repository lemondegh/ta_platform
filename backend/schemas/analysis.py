"""
분석 관련 Pydantic 스키마
API 요청/응답의 직렬화 및 검증을 담당합니다.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ─── 요청 스키마 ────────────────────────────────────────────

class AnalysisOptions(BaseModel):
    """분석 옵션"""
    enable_sentiment: bool = Field(default=True, description="감성 분석 활성화")
    enable_attributes: bool = Field(default=True, description="속성 추출 활성화")


class AnalysisSubmitRequest(BaseModel):
    """분석 요청 (POST /analyze/submit)"""
    text: str = Field(
        ...,
        min_length=1,
        max_length=50000,
        description="분석할 텍스트 원문"
    )
    options: AnalysisOptions = Field(default_factory=AnalysisOptions)


# ─── 응답 스키마 ────────────────────────────────────────────

class TokenInfo(BaseModel):
    """토큰 정보"""
    word: str
    pos: str
    text: str = ""
    lemma: str = ""
    is_stop: bool = False


class AttributeInfo(BaseModel):
    """추출된 속성 정보"""
    keyword: str
    category: Optional[str] = None
    score: float
    source: str = Field(description="dictionary | tfidf | merged")
    synonyms: list[str] = []
    # Frontend compatibility fields
    attribute: str = ""
    matched_terms: list[str] = []


class SentimentResult(BaseModel):
    """감성 분석 결과"""
    label: str = Field(description="positive | negative | neutral")
    confidence: float = Field(ge=0.0, le=1.0)
    probabilities: dict[str, float] = {}
    # Frontend compatibility fields
    score: float = 0.0
    positive: float = 0.0
    negative: float = 0.0
    neutral: float = 0.0


class AnalysisSubmitResponse(BaseModel):
    """분석 요청 응답 (즉시 반환)"""
    document_id: str
    status: str = "pending"
    message: str = "분석이 백그라운드에서 시작되었습니다."


class AnalysisResultResponse(BaseModel):
    """분석 결과 응답 (GET /analyze/result/{id})"""
    document_id: str
    status: str
    raw_text: Optional[str] = None
    cleaned_text: Optional[str] = None
    original_text: Optional[str] = None
    preprocessed_text: Optional[str] = None
    tokens: Optional[list[TokenInfo]] = None
    token_count: Optional[int] = None
    attributes: Optional[list[AttributeInfo]] = None
    sentiment: Optional[SentimentResult] = None
    error_message: Optional[str] = None
    error: Optional[str] = None
    processing_time_ms: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class AnalysisHistoryItem(BaseModel):
    """분석 이력 아이템"""
    document_id: str
    status: str
    raw_text_preview: str = Field(description="원문 미리보기 (100자)")
    original_text: Optional[str] = None
    sentiment_label: Optional[str] = None
    created_at: datetime
    processing_time_ms: Optional[int] = None
    attribute_count: int = 0


class AnalysisHistoryResponse(BaseModel):
    """분석 이력 목록 응답"""
    items: list[AnalysisHistoryItem]
    total: int
    page: int
    page_size: int
    total_pages: int = 1
