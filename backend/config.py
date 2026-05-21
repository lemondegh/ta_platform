"""
애플리케이션 설정 모듈
환경 변수 또는 .env 파일에서 설정을 로드합니다.
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field


BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    """애플리케이션 전역 설정"""

    # App
    APP_NAME: str = "AGV Text Analysis API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # API
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ]

    # Database
    DATABASE_URL: str = Field(
        default=f"sqlite+aiosqlite:///{BASE_DIR / 'data' / 'app.db'}",
        description="SQLAlchemy 비동기 DB URL"
    )

    # NLP Settings
    TFIDF_MAX_FEATURES: int = 5000
    TFIDF_NGRAM_RANGE: tuple[int, int] = (1, 2)
    ATTRIBUTE_DICT_WEIGHT: float = 0.6
    ATTRIBUTE_TFIDF_WEIGHT: float = 0.4
    TFIDF_SCORE_THRESHOLD: float = 0.1

    # Sentiment Model
    MODEL_PATH: str = str(BASE_DIR / "ml" / "models" / "sentiment_model.json")
    VECTORIZER_PATH: str = str(BASE_DIR / "ml" / "models" / "tfidf_vectorizer.joblib")
    SENTIMENT_LABELS: list[str] = ["positive", "negative", "neutral"]

    # Optuna
    OPTUNA_N_TRIALS: int = 50
    OPTUNA_CV_FOLDS: int = 3

    # Processing
    MAX_TEXT_LENGTH: int = 50000
    VALID_POS_TAGS: list[str] = ["Noun", "Verb", "Adjective", "Adverb"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
