"""
사전 관리 API 엔드포인트

카테고리 트리 CRUD, 용어 CRUD, CSV 업로드, 메모리 동기화 API를 제공합니다.
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas.dictionary import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    TermCreate,
    TermUpdate,
    TermResponse,
    TermListResponse,
    CsvUploadResult,
    SyncResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dictionary", tags=["사전 관리"])


def _get_services():
    """사전 서비스 + 속성 추출기 의존성"""
    from main import dictionary_service, attribute_extractor
    return dictionary_service, attribute_extractor


# ─── 카테고리 API ──────────────────────────────────────────

@router.get(
    "/categories",
    summary="카테고리 트리 조회",
    description="도메인별 용어 분류를 위한 전체 카테고리 트리를 반환합니다.",
)
async def get_categories(
    db: AsyncSession = Depends(get_db),
):
    dict_service, _ = _get_services()
    tree = await dict_service.get_category_tree(db)
    return tree


@router.post(
    "/categories",
    summary="카테고리 생성",
)
async def create_category(
    request: CategoryCreate,
    db: AsyncSession = Depends(get_db),
):
    dict_service, _ = _get_services()
    category = await dict_service.create_category(
        db,
        name=request.name,
        parent_id=request.parent_id,
        sort_order=request.sort_order,
    )
    return {
        "id": category.id,
        "name": category.name,
        "parent_id": category.parent_id,
        "sort_order": category.sort_order,
    }


@router.put(
    "/categories/{category_id}",
    summary="카테고리 수정",
)
async def update_category(
    category_id: int,
    request: CategoryUpdate,
    db: AsyncSession = Depends(get_db),
):
    dict_service, _ = _get_services()
    category = await dict_service.update_category(
        db,
        category_id=category_id,
        name=request.name,
        parent_id=request.parent_id,
        sort_order=request.sort_order,
    )
    if not category:
        raise HTTPException(status_code=404, detail="카테고리를 찾을 수 없습니다.")
    return {
        "id": category.id,
        "name": category.name,
        "parent_id": category.parent_id,
        "sort_order": category.sort_order,
    }


@router.delete(
    "/categories/{category_id}",
    summary="카테고리 삭제",
)
async def delete_category(
    category_id: int,
    db: AsyncSession = Depends(get_db),
):
    dict_service, _ = _get_services()
    success = await dict_service.delete_category(db, category_id)
    if not success:
        raise HTTPException(status_code=404, detail="카테고리를 찾을 수 없습니다.")
    return {"message": "카테고리가 삭제되었습니다."}


# ─── 용어 API ──────────────────────────────────────────────

@router.get(
    "/terms",
    response_model=TermListResponse,
    summary="용어 목록 조회",
    description="검색, 필터링, 페이지네이션을 지원하는 용어 목록 조회입니다.",
)
async def get_terms(
    category_id: Optional[int] = Query(default=None, description="카테고리 필터"),
    search: Optional[str] = Query(default=None, description="검색어"),
    is_active: Optional[bool] = Query(default=None, description="활성 상태 필터"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    dict_service, _ = _get_services()
    terms, total = await dict_service.get_terms(
        db,
        category_id=category_id,
        search=search,
        is_active=is_active,
        page=page,
        page_size=page_size,
    )

    items = [
        TermResponse(
            id=t.id,
            category_id=t.category_id,
            primary_term=t.primary_term,
            synonyms=t.synonyms or [],
            weight=t.weight,
            is_active=t.is_active,
            created_at=t.created_at,
            updated_at=t.updated_at,
        )
        for t in terms
    ]

    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return TermListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post(
    "/terms",
    response_model=TermResponse,
    summary="용어 등록",
)
async def create_term(
    request: TermCreate,
    db: AsyncSession = Depends(get_db),
):
    dict_service, _ = _get_services()
    term = await dict_service.create_term(
        db,
        category_id=request.category_id,
        primary_term=request.primary_term,
        synonyms=request.synonyms,
        weight=request.weight,
        is_active=request.is_active,
    )
    return TermResponse(
        id=term.id,
        category_id=term.category_id,
        primary_term=term.primary_term,
        synonyms=term.synonyms or [],
        weight=term.weight,
        is_active=term.is_active,
        created_at=term.created_at,
        updated_at=term.updated_at,
    )


@router.put(
    "/terms/{term_id}",
    response_model=TermResponse,
    summary="용어 수정",
)
async def update_term(
    term_id: int,
    request: TermUpdate,
    db: AsyncSession = Depends(get_db),
):
    dict_service, _ = _get_services()
    update_data = request.model_dump(exclude_none=True)
    term = await dict_service.update_term(db, term_id, **update_data)
    if not term:
        raise HTTPException(status_code=404, detail="용어를 찾을 수 없습니다.")
    return TermResponse(
        id=term.id,
        category_id=term.category_id,
        primary_term=term.primary_term,
        synonyms=term.synonyms or [],
        weight=term.weight,
        is_active=term.is_active,
        created_at=term.created_at,
        updated_at=term.updated_at,
    )


@router.delete(
    "/terms/{term_id}",
    summary="용어 삭제",
)
async def delete_term(
    term_id: int,
    db: AsyncSession = Depends(get_db),
):
    dict_service, _ = _get_services()
    success = await dict_service.delete_term(db, term_id)
    if not success:
        raise HTTPException(status_code=404, detail="용어를 찾을 수 없습니다.")
    return {"message": "용어가 삭제되었습니다."}


# ─── CSV 업로드 ─────────────────────────────────────────────

@router.post(
    "/upload-csv",
    response_model=CsvUploadResult,
    summary="CSV 대량 업로드",
    description="CSV 파일을 업로드하여 용어를 대량 등록/수정합니다. "
                "형식: category_name, primary_term, synonyms, weight, is_active",
)
async def upload_csv(
    file: UploadFile = File(..., description="CSV 파일"),
    db: AsyncSession = Depends(get_db),
):
    dict_service, _ = _get_services()

    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="CSV 파일만 업로드 가능합니다.")

    content = await file.read()
    csv_text = content.decode("utf-8-sig")  # BOM 처리

    result = await dict_service.upload_csv(db, csv_text)
    
    imported_terms = result.get("inserted", 0) + result.get("updated", 0)
    skipped_terms = result.get("skipped", 0)
    errors = result.get("errors", [])
    status = "failed" if errors and not imported_terms else "success"
    message = f"CSV 업로드 성공: {imported_terms}개 용어 임포트, {skipped_terms}개 건너뜀"
    if errors:
        message += f" ({len(errors)}건 에러 발생)"

    return CsvUploadResult(
        total_rows=result.get("total_rows", 0),
        inserted=result.get("inserted", 0),
        updated=result.get("updated", 0),
        skipped=result.get("skipped", 0),
        errors=errors,
        status=status,
        message=message,
        imported_terms=imported_terms,
        skipped_terms=skipped_terms,
    )


# ─── 메모리 동기화 ──────────────────────────────────────────

@router.post(
    "/sync",
    response_model=SyncResponse,
    summary="메모리 동기화",
    description="변경된 사전 데이터를 백엔드 분석 엔진 메모리에 즉시 동기화합니다.",
)
async def sync_dictionary(
    db: AsyncSession = Depends(get_db),
):
    dict_service, extractor = _get_services()

    # DB에서 전체 사전 데이터 내보내기
    dictionary_data = await dict_service.export_dictionary_data(db)

    # 속성 추출 엔진에 핫 리로드
    extractor.reload_dictionary(dictionary_data)
    stats = extractor.get_dictionary_stats()

    return SyncResponse(
        success=True,
        total_categories=stats["total_categories"],
        total_terms=stats["total_terms"],
        message="사전 데이터가 분석 엔진 메모리에 동기화되었습니다.",
        status="success",
        synced_terms=stats["total_terms"],
        synced_categories=stats["total_categories"],
    )
