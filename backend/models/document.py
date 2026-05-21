"""
분석 문서 모델
텍스트 분석 요청 및 결과를 저장합니다.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, JSON, Integer, DateTime, Enum as SAEnum
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON

from database import Base


class Document(Base):
    """분석 문서 테이블"""
    __tablename__ = "documents"

    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        comment="고유 식별자 (UUID)"
    )
    raw_text = Column(
        Text,
        nullable=False,
        comment="원본 텍스트"
    )
    cleaned_text = Column(
        Text,
        nullable=True,
        comment="정제된 텍스트"
    )
    tokens = Column(
        JSON,
        nullable=True,
        comment="형태소 분석 토큰 목록"
    )
    attributes = Column(
        JSON,
        nullable=True,
        comment="추출된 속성 목록 (키워드, 카테고리, 점수)"
    )
    sentiment = Column(
        JSON,
        nullable=True,
        comment="감성 분석 결과 (레이블, 확률)"
    )
    status = Column(
        String(20),
        nullable=False,
        default="pending",
        comment="처리 상태: pending, processing, completed, failed"
    )
    error_message = Column(
        Text,
        nullable=True,
        comment="실패 시 에러 메시지"
    )
    processing_time_ms = Column(
        Integer,
        nullable=True,
        comment="처리 소요 시간 (밀리초)"
    )
    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        comment="생성 시각"
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        comment="수정 시각"
    )

    def __repr__(self):
        return f"<Document(id={self.id}, status={self.status})>"
