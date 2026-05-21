"""
사전 관리 서비스

도메인 사전의 카테고리 및 용어 CRUD, CSV 업로드, 메모리 동기화를 담당합니다.
"""
import io
import csv
import json
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete
from sqlalchemy.orm import selectinload

from models.dictionary import Category, Term

logger = logging.getLogger(__name__)


class DictionaryService:
    """사전 관리 서비스"""

    def __init__(self):
        pass

    # ─── 카테고리 CRUD ──────────────────────────────────────

    async def get_category_tree(
        self,
        db: AsyncSession,
    ) -> List[Dict[str, Any]]:
        """카테고리 트리 전체 조회 (계층 구조)"""
        result = await db.execute(
            select(Category)
            .where(Category.parent_id.is_(None))
            .order_by(Category.sort_order)
        )
        root_categories = result.scalars().all()
        return [await self._build_category_node(db, cat) for cat in root_categories]

    async def _build_category_node(
        self,
        db: AsyncSession,
        category: Category,
    ) -> Dict[str, Any]:
        """재귀적으로 카테고리 노드 구축"""
        # 자식 카테고리 조회
        children_result = await db.execute(
            select(Category)
            .where(Category.parent_id == category.id)
            .order_by(Category.sort_order)
        )
        children = children_result.scalars().all()

        # 용어 수 조회
        term_count_result = await db.execute(
            select(func.count(Term.id))
            .where(Term.category_id == category.id)
        )
        term_count = term_count_result.scalar() or 0

        node = {
            "id": category.id,
            "name": category.name,
            "parent_id": category.parent_id,
            "sort_order": category.sort_order,
            "term_count": term_count,
            "created_at": category.created_at.isoformat() if category.created_at else None,
            "children": [
                await self._build_category_node(db, child)
                for child in children
            ],
        }
        return node

    async def create_category(
        self,
        db: AsyncSession,
        name: str,
        parent_id: Optional[int] = None,
        sort_order: int = 0,
    ) -> Category:
        """카테고리 생성"""
        category = Category(
            name=name,
            parent_id=parent_id,
            sort_order=sort_order,
        )
        db.add(category)
        await db.flush()
        await db.commit()
        await db.refresh(category)
        return category

    async def update_category(
        self,
        db: AsyncSession,
        category_id: int,
        name: Optional[str] = None,
        parent_id: Optional[int] = None,
        sort_order: Optional[int] = None,
    ) -> Optional[Category]:
        """카테고리 수정"""
        result = await db.execute(
            select(Category).where(Category.id == category_id)
        )
        category = result.scalar_one_or_none()
        if not category:
            return None

        if name is not None:
            category.name = name
        if parent_id is not None:
            category.parent_id = parent_id
        if sort_order is not None:
            category.sort_order = sort_order

        await db.commit()
        await db.refresh(category)
        return category

    async def delete_category(
        self,
        db: AsyncSession,
        category_id: int,
    ) -> bool:
        """카테고리 삭제 (하위 카테고리 및 용어 CASCADE)"""
        result = await db.execute(
            select(Category).where(Category.id == category_id)
        )
        category = result.scalar_one_or_none()
        if not category:
            return False

        await db.delete(category)
        await db.commit()
        return True

    # ─── 용어 CRUD ──────────────────────────────────────────

    async def get_terms(
        self,
        db: AsyncSession,
        category_id: Optional[int] = None,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple:
        """
        용어 목록 조회 (검색, 필터, 페이지네이션)

        Returns:
            (terms, total_count)
        """
        query = select(Term)
        count_query = select(func.count(Term.id))

        if category_id is not None:
            query = query.where(Term.category_id == category_id)
            count_query = count_query.where(Term.category_id == category_id)

        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                Term.primary_term.ilike(search_pattern)
            )
            count_query = count_query.where(
                Term.primary_term.ilike(search_pattern)
            )

        if is_active is not None:
            query = query.where(Term.is_active == is_active)
            count_query = count_query.where(Term.is_active == is_active)

        # 전체 수
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        # 페이지 데이터
        offset = (page - 1) * page_size
        result = await db.execute(
            query.order_by(Term.primary_term).offset(offset).limit(page_size)
        )
        terms = result.scalars().all()

        return terms, total

    async def create_term(
        self,
        db: AsyncSession,
        category_id: int,
        primary_term: str,
        synonyms: List[str] = None,
        weight: float = 1.0,
        is_active: bool = True,
    ) -> Term:
        """용어 생성"""
        term = Term(
            category_id=category_id,
            primary_term=primary_term,
            synonyms=synonyms or [],
            weight=weight,
            is_active=is_active,
        )
        db.add(term)
        await db.flush()
        await db.commit()
        await db.refresh(term)
        return term

    async def update_term(
        self,
        db: AsyncSession,
        term_id: int,
        **kwargs,
    ) -> Optional[Term]:
        """용어 수정"""
        result = await db.execute(
            select(Term).where(Term.id == term_id)
        )
        term = result.scalar_one_or_none()
        if not term:
            return None

        for key, value in kwargs.items():
            if value is not None and hasattr(term, key):
                setattr(term, key, value)

        await db.commit()
        await db.refresh(term)
        return term

    async def delete_term(
        self,
        db: AsyncSession,
        term_id: int,
    ) -> bool:
        """용어 삭제"""
        result = await db.execute(
            select(Term).where(Term.id == term_id)
        )
        term = result.scalar_one_or_none()
        if not term:
            return False

        await db.delete(term)
        await db.commit()
        return True

    # ─── CSV 업로드 ─────────────────────────────────────────

    async def upload_csv(
        self,
        db: AsyncSession,
        csv_content: str,
    ) -> Dict[str, Any]:
        """
        CSV 대량 업로드

        CSV 형식: category_name, primary_term, synonyms(쉼표구분), weight, is_active
        """
        reader = csv.DictReader(io.StringIO(csv_content))
        inserted = 0
        updated = 0
        skipped = 0
        errors = []
        total = 0

        for row_num, row in enumerate(reader, start=2):
            total += 1
            try:
                primary_term = row.get("primary_term", "").strip()
                if not primary_term:
                    skipped += 1
                    continue

                category_name = row.get("category_name", "").strip()
                synonyms_str = row.get("synonyms", "").strip()
                weight = float(row.get("weight", 1.0))
                is_active = row.get("is_active", "true").lower() in ("true", "1", "yes")

                # 카테고리 찾기/생성
                category_id = None
                if category_name:
                    cat_result = await db.execute(
                        select(Category).where(Category.name == category_name)
                    )
                    category = cat_result.scalar_one_or_none()
                    if not category:
                        category = Category(name=category_name)
                        db.add(category)
                        await db.flush()
                    category_id = category.id

                # 동의어 파싱
                synonyms = [
                    s.strip()
                    for s in synonyms_str.split(",")
                    if s.strip()
                ] if synonyms_str else []

                # 기존 용어 확인
                existing_result = await db.execute(
                    select(Term).where(Term.primary_term == primary_term)
                )
                existing = existing_result.scalar_one_or_none()

                if existing:
                    existing.synonyms = synonyms
                    existing.weight = weight
                    existing.is_active = is_active
                    if category_id:
                        existing.category_id = category_id
                    updated += 1
                else:
                    if not category_id:
                        skipped += 1
                        errors.append(f"행 {row_num}: 카테고리 없이 새 용어를 등록할 수 없습니다.")
                        continue
                    term = Term(
                        category_id=category_id,
                        primary_term=primary_term,
                        synonyms=synonyms,
                        weight=weight,
                        is_active=is_active,
                    )
                    db.add(term)
                    inserted += 1

            except Exception as e:
                errors.append(f"행 {row_num}: {str(e)}")
                skipped += 1

        await db.commit()

        return {
            "total_rows": total,
            "inserted": inserted,
            "updated": updated,
            "skipped": skipped,
            "errors": errors[:10],  # 최대 10개 에러만 반환
        }

    # ─── 사전 데이터 내보내기 (메모리 동기화용) ──────────────

    async def export_dictionary_data(
        self,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """
        전체 사전 데이터를 AttributeExtractor에 로드 가능한 형식으로 내보냅니다.
        """
        # 카테고리 트리
        category_tree = await self.get_category_tree(db)

        # 모든 활성 용어
        result = await db.execute(select(Term))
        all_terms = result.scalars().all()

        terms_data = [
            {
                "category_id": t.category_id,
                "primary_term": t.primary_term,
                "synonyms": t.synonyms or [],
                "weight": t.weight,
                "is_active": t.is_active,
            }
            for t in all_terms
        ]

        return {
            "categories": category_tree,
            "terms": terms_data,
            "stopwords": [],  # 불용어는 preprocessor에서 관리
        }

    # ─── 초기 사전 데이터 시딩 ──────────────────────────────

    async def seed_from_json(
        self,
        db: AsyncSession,
        json_path: str,
    ):
        """JSON 파일에서 초기 사전 데이터를 시딩합니다."""
        path = Path(json_path)
        if not path.exists():
            logger.warning(f"시드 파일이 없습니다: {json_path}")
            return

        # 이미 데이터가 있으면 스킵
        count_result = await db.execute(select(func.count(Category.id)))
        existing_count = count_result.scalar() or 0
        if existing_count > 0:
            logger.info("사전 데이터가 이미 존재합니다. 시딩을 건너뜁니다.")
            return

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # 카테고리 시딩
        await self._seed_categories(db, data.get("categories", []))

        # 용어 시딩
        for term_data in data.get("terms", []):
            term = Term(
                category_id=term_data["category_id"],
                primary_term=term_data["primary_term"],
                synonyms=term_data.get("synonyms", []),
                weight=term_data.get("weight", 1.0),
                is_active=term_data.get("is_active", True),
            )
            db.add(term)

        await db.commit()
        logger.info("초기 사전 데이터 시딩 완료")

    async def _seed_categories(
        self,
        db: AsyncSession,
        categories: List[Dict],
        parent_id: Optional[int] = None,
    ):
        """카테고리 트리 재귀적 시딩"""
        for cat_data in categories:
            category = Category(
                id=cat_data["id"],
                name=cat_data["name"],
                parent_id=parent_id,
                sort_order=cat_data.get("sort_order", 0),
            )
            db.add(category)
            await db.flush()

            children = cat_data.get("children", [])
            if children:
                await self._seed_categories(db, children, category.id)
