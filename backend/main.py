"""
AGV 텍스트 분석 API - FastAPI 애플리케이션 엔트리포인트

모듈 1~4를 통합하여 비동기 REST API를 제공합니다.
- 앱 시작 시 DB 초기화, 사전 시딩, 분석 모듈 로딩
- CORS 설정으로 프론트엔드 연동 지원
"""
import json
import logging
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import init_db, close_db, async_session_factory
from modules.preprocessor import TextPreprocessor
from modules.attribute_extractor import AttributeExtractor
from modules.sentiment_analyzer import SentimentAnalyzer
from services.analysis_service import AnalysisService
from services.dictionary_service import DictionaryService
from routers.analysis import router as analysis_router
from routers.dictionary import router as dictionary_router

# ─── 로깅 설정 ──────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ─── 글로벌 모듈 인스턴스 ────────────────────────────────────

preprocessor = TextPreprocessor()
attribute_extractor = AttributeExtractor()
sentiment_analyzer = SentimentAnalyzer(
    model_path=settings.MODEL_PATH,
    vectorizer_path=settings.VECTORIZER_PATH,
)
analysis_service = AnalysisService(
    preprocessor=preprocessor,
    attribute_extractor=attribute_extractor,
    sentiment_analyzer=sentiment_analyzer,
)
dictionary_service = DictionaryService()


# ─── 라이프사이클 ────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """앱 시작/종료 라이프사이클"""

    # ── 시작 ──
    logger.info("=" * 60)
    logger.info(f"{settings.APP_NAME} v{settings.APP_VERSION} 시작")
    logger.info("=" * 60)

    # DB 초기화
    await init_db()
    logger.info("데이터베이스 초기화 완료")

    # 사전 시딩 (최초 실행 시)
    seed_path = Path(__file__).parent / "data" / "sample_dictionary.json"
    async with async_session_factory() as db:
        await dictionary_service.seed_from_json(db, str(seed_path))

        # 사전 데이터를 속성 추출 엔진에 로드
        dict_data = await dictionary_service.export_dictionary_data(db)
        attribute_extractor.load_dictionary(dict_data)

    stats = attribute_extractor.get_dictionary_stats()
    logger.info(
        f"사전 데이터 로드: {stats['total_terms']}개 용어, "
        f"{stats['total_categories']}개 카테고리"
    )

    # 감성 분석 모델 상태
    if sentiment_analyzer.is_model_loaded:
        logger.info("감성 분석 ML 모델 로드됨")
    else:
        logger.info("감성 분석: 규칙 기반 모드 (ml/trainer.py로 모델 학습 가능)")

    logger.info("서버 준비 완료!")

    yield

    # ── 종료 ──
    await close_db()
    logger.info("서버 종료")


# ─── FastAPI 앱 생성 ─────────────────────────────────────────

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "텍스트 전처리, 속성 추출, 감성 분석을 수행하는 비동기 REST API입니다.\n\n"
        "**모듈 구성:**\n"
        "- 모듈 1: 전처리 및 형태소 분석 파이프라인\n"
        "- 모듈 2: 하이브리드 속성 추출 엔진 (사전 + TF-IDF)\n"
        "- 모듈 3: XGBoost 감성 분석 모델\n"
        "- 모듈 4: 비동기 REST API 인터페이스\n"
    ),
    lifespan=lifespan,
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 등록
app.include_router(analysis_router, prefix=settings.API_V1_PREFIX)
app.include_router(dictionary_router, prefix=settings.API_V1_PREFIX)


# ─── 헬스 체크 ───────────────────────────────────────────────

@app.get("/", tags=["시스템"])
async def root():
    """API 루트 - 헬스 체크"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "modules": {
            "preprocessor": preprocessor._tagger_type,
            "attribute_extractor": attribute_extractor.get_dictionary_stats(),
            "sentiment_analyzer": {
                "model_loaded": sentiment_analyzer.is_model_loaded,
                "mode": "ml" if sentiment_analyzer.is_model_loaded else "rule_based",
            },
        },
    }


@app.get("/health", tags=["시스템"])
async def health_check():
    """상세 헬스 체크"""
    return {"status": "healthy"}
