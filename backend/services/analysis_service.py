"""
분석 워크플로우 오케스트레이션 서비스

전처리 → 속성 추출 → 감성 분석의 전체 파이프라인을 관리하고,
비동기 백그라운드 작업으로 실행합니다.
"""
import time
import json
import logging
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc

from models.document import Document
from modules.preprocessor import TextPreprocessor
from modules.attribute_extractor import AttributeExtractor
from modules.sentiment_analyzer import SentimentAnalyzer

logger = logging.getLogger(__name__)


class AnalysisService:
    """분석 파이프라인 서비스"""

    def __init__(
        self,
        preprocessor: TextPreprocessor,
        attribute_extractor: AttributeExtractor,
        sentiment_analyzer: SentimentAnalyzer,
    ):
        self.preprocessor = preprocessor
        self.extractor = attribute_extractor
        self.analyzer = sentiment_analyzer

    async def submit_analysis(
        self,
        db: AsyncSession,
        raw_text: str,
        options: Optional[dict] = None,
    ) -> str:
        """
        분석 요청을 접수하고 document_id를 반환합니다.

        Args:
            db: 데이터베이스 세션
            raw_text: 분석할 텍스트
            options: 분석 옵션

        Returns:
            생성된 document_id
        """
        document = Document(raw_text=raw_text, status="pending")
        db.add(document)
        await db.flush()
        doc_id = document.id
        await db.commit()
        logger.info(f"분석 요청 접수: document_id={doc_id}")
        return doc_id

    async def run_analysis(
        self,
        db: AsyncSession,
        document_id: str,
        enable_attributes: bool = True,
        enable_sentiment: bool = True,
    ):
        """
        백그라운드에서 실행되는 분석 워크플로우

        Args:
            db: 데이터베이스 세션
            document_id: 문서 ID
            enable_attributes: 속성 추출 활성화
            enable_sentiment: 감성 분석 활성화
        """
        start_time = time.time()

        try:
            # 문서 조회
            result = await db.execute(
                select(Document).where(Document.id == document_id)
            )
            document = result.scalar_one_or_none()
            if not document:
                logger.error(f"문서를 찾을 수 없습니다: {document_id}")
                return

            # 상태 업데이트: processing
            document.status = "processing"
            await db.commit()

            # 1단계: 전처리
            logger.info(f"[{document_id}] 전처리 시작")
            preprocessed = self.preprocessor.process(document.raw_text)
            document.cleaned_text = preprocessed["cleaned_text"]
            document.tokens = preprocessed["tokens"]

            # 2단계: 속성 추출
            if enable_attributes:
                logger.info(f"[{document_id}] 속성 추출 시작")
                attributes = self.extractor.extract_attributes(preprocessed)
                document.attributes = attributes
            else:
                document.attributes = []

            # 3단계: 감성 분석
            if enable_sentiment:
                logger.info(f"[{document_id}] 감성 분석 시작")
                sentiment = self.analyzer.predict(preprocessed)
                document.sentiment = sentiment
            else:
                document.sentiment = None

            # 완료
            processing_time = int((time.time() - start_time) * 1000)
            document.processing_time_ms = processing_time
            document.status = "completed"
            await db.commit()
            logger.info(
                f"[{document_id}] 분석 완료 ({processing_time}ms)"
            )

        except Exception as e:
            logger.error(f"[{document_id}] 분석 실패: {e}", exc_info=True)
            try:
                result = await db.execute(
                    select(Document).where(Document.id == document_id)
                )
                document = result.scalar_one_or_none()
                if document:
                    document.status = "failed"
                    document.error_message = str(e)
                    await db.commit()
            except Exception:
                pass

    async def get_result(
        self,
        db: AsyncSession,
        document_id: str,
    ) -> Optional[Document]:
        """분석 결과 조회"""
        result = await db.execute(
            select(Document).where(Document.id == document_id)
        )
        return result.scalar_one_or_none()

    async def get_history(
        self,
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple:
        """
        분석 이력 조회 (페이지네이션)

        Returns:
            (documents, total_count)
        """
        offset = (page - 1) * page_size

        # 전체 수 조회
        count_result = await db.execute(select(func.count(Document.id)))
        total = count_result.scalar()

        # 페이지 데이터 조회
        result = await db.execute(
            select(Document)
            .order_by(desc(Document.created_at))
            .offset(offset)
            .limit(page_size)
        )
        documents = result.scalars().all()

        return documents, total
