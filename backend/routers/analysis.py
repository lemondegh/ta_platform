"""
모듈 4: 분석 API 엔드포인트

텍스트 분석 요청 제출, 결과 조회, 이력 관리를 위한 비동기 REST API입니다.
"""
import json
import logging
from typing import Optional

from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas.analysis import (
    AnalysisSubmitRequest,
    AnalysisSubmitResponse,
    AnalysisResultResponse,
    AnalysisHistoryResponse,
    AnalysisHistoryItem,
    TokenInfo,
    AttributeInfo,
    SentimentResult,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analyze", tags=["분석"])


def _get_analysis_service():
    """분석 서비스 의존성 (main.py에서 주입)"""
    from main import analysis_service
    return analysis_service


def safe_parse_json(val):
    """JSON 데이터를 안전하게 파싱하여 리스트/딕셔너리로 반환"""
    if val is None:
        return None
    if isinstance(val, (list, dict)):
        return val
    if isinstance(val, str):
        try:
            return json.loads(val)
        except Exception as e:
            logger.warning(f"JSON 파싱 실패: {e}, 값: {val[:100]}...")
            return None
    return None


# ─── POST /analyze/submit ──────────────────────────────────

@router.post(
    "/submit",
    response_model=AnalysisSubmitResponse,
    summary="텍스트 분석 요청",
    description="텍스트 원문을 받아 고유 식별자(document_id)를 즉시 반환하고, "
                "백그라운드에서 분석 워크플로우를 실행합니다.",
)
async def submit_analysis(
    request: AnalysisSubmitRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    service = _get_analysis_service()

    # 1. 문서 등록 및 ID 즉시 반환
    document_id = await service.submit_analysis(db, request.text)

    # 2. 백그라운드 분석 작업 예약
    async def _run_background_analysis():
        from database import async_session_factory
        async with async_session_factory() as bg_session:
            try:
                await service.run_analysis(
                    bg_session,
                    document_id,
                    enable_attributes=request.options.enable_attributes,
                    enable_sentiment=request.options.enable_sentiment,
                )
            except Exception as e:
                logger.error(f"백그라운드 분석 실패: {e}", exc_info=True)

    background_tasks.add_task(_run_background_analysis)

    return AnalysisSubmitResponse(
        document_id=document_id,
        status="pending",
        message="분석이 백그라운드에서 시작되었습니다.",
    )


# ─── GET /analyze/result/{document_id} ─────────────────────

@router.get(
    "/result/{document_id}",
    response_model=AnalysisResultResponse,
    summary="분석 결과 조회",
    description="프론트엔드의 폴링 요청에 대응하여 분석 결과 JSON 데이터를 반환합니다.",
)
async def get_analysis_result(
    document_id: str,
    db: AsyncSession = Depends(get_db),
):
    service = _get_analysis_service()
    document = await service.get_result(db, document_id)

    if not document:
        raise HTTPException(
            status_code=404,
            detail=f"문서를 찾을 수 없습니다: {document_id}",
        )

    # 토큰 변환 및 매핑
    tokens = None
    tokens_data = safe_parse_json(document.tokens)
    if isinstance(tokens_data, list):
        tokens = []
        for t in tokens_data:
            if isinstance(t, dict):
                t_word = t.get("word") or t.get("text") or ""
                t_pos = t.get("pos", "")
                
                # POS 태그 대소문자 매핑 (koNLPy -> frontend)
                pos_mapping = {
                    "Noun": "NOUN",
                    "Verb": "VERB",
                    "Adjective": "ADJ",
                    "Adverb": "ADV",
                }
                t_pos_mapped = pos_mapping.get(t_pos, t_pos.upper())

                tokens.append(TokenInfo(
                    word=t_word,
                    pos=t_pos_mapped,
                    text=t_word,
                    lemma=t.get("lemma") or t_word,
                    is_stop=t.get("is_stop", False)
                ))

    # 속성 변환 및 매핑
    attributes = None
    attributes_data = safe_parse_json(document.attributes)
    if isinstance(attributes_data, list):
        attributes = []
        for a in attributes_data:
            if isinstance(a, dict):
                keyword = a.get("keyword") or a.get("attribute") or ""
                synonyms = a.get("synonyms") or a.get("matched_terms") or []
                attributes.append(AttributeInfo(
                    keyword=keyword,
                    category=a.get("category"),
                    score=a.get("score", 0.0),
                    source=a.get("source", "merged"),
                    synonyms=synonyms,
                    attribute=keyword,
                    matched_terms=synonyms
                ))

    # 감성 변환 및 매핑
    sentiment = None
    sentiment_data = safe_parse_json(document.sentiment)
    if isinstance(sentiment_data, dict):
        label = sentiment_data.get("label", "neutral")
        confidence = sentiment_data.get("confidence", 0.5)
        probs = sentiment_data.get("probabilities", {})
        pos_val = probs.get("positive", 0.0)
        neg_val = probs.get("negative", 0.0)
        neu_val = probs.get("neutral", 0.0)
        score_val = pos_val - neg_val
        if "score" in sentiment_data:
            score_val = sentiment_data.get("score", 0.0)

        sentiment = SentimentResult(
            label=label,
            confidence=confidence,
            probabilities=probs,
            score=score_val,
            positive=pos_val,
            negative=neg_val,
            neutral=neu_val
        )

    return AnalysisResultResponse(
        document_id=document.id,
        status=document.status,
        raw_text=document.raw_text,
        cleaned_text=document.cleaned_text,
        original_text=document.raw_text,
        preprocessed_text=document.cleaned_text,
        tokens=tokens,
        token_count=len(tokens) if tokens else None,
        attributes=attributes,
        sentiment=sentiment,
        error_message=document.error_message,
        processing_time_ms=document.processing_time_ms,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )


# ─── GET /analyze/history ──────────────────────────────────

@router.get(
    "/history",
    response_model=AnalysisHistoryResponse,
    summary="분석 이력 목록 조회",
    description="분석 이력을 페이지네이션하여 조회합니다.",
)
async def get_analysis_history(
    page: int = Query(default=1, ge=1, description="페이지 번호"),
    page_size: int = Query(default=20, ge=1, le=100, description="페이지 크기"),
    db: AsyncSession = Depends(get_db),
):
    service = _get_analysis_service()
    documents, total = await service.get_history(db, page, page_size)

    items = []
    for doc in documents:
        sentiment_label = None
        sent_data = safe_parse_json(doc.sentiment)
        if isinstance(sent_data, dict):
            sentiment_label = sent_data.get("label")

        attr_count = 0
        attr_data = safe_parse_json(doc.attributes)
        if isinstance(attr_data, list):
            attr_count = len(attr_data)

        items.append(
            AnalysisHistoryItem(
                document_id=doc.id,
                status=doc.status,
                raw_text_preview=doc.raw_text[:100] if doc.raw_text else "",
                original_text=doc.raw_text,
                sentiment_label=sentiment_label,
                created_at=doc.created_at,
                processing_time_ms=doc.processing_time_ms,
                attribute_count=attr_count,
            )
        )

    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return AnalysisHistoryResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
