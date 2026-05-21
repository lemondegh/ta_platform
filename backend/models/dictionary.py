"""
도메인 사전 모델
카테고리(계층 구조)와 용어(대표어, 동의어, 가중치)를 관리합니다.
"""
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Text, JSON,
    DateTime, ForeignKey,
)
from sqlalchemy.orm import relationship

from database import Base


class Category(Base):
    """카테고리 테이블 (계층 트리 구조)"""
    __tablename__ = "categories"

    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    name = Column(
        String(100),
        nullable=False,
        comment="카테고리 이름"
    )
    parent_id = Column(
        Integer,
        ForeignKey("categories.id", ondelete="CASCADE"),
        nullable=True,
        comment="상위 카테고리 ID (NULL이면 루트)"
    )
    sort_order = Column(
        Integer,
        nullable=False,
        default=0,
        comment="정렬 순서"
    )
    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # Self-referential relationship for tree structure
    parent = relationship(
        "Category",
        remote_side=[id],
        back_populates="children",
    )
    children = relationship(
        "Category",
        back_populates="parent",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    terms = relationship(
        "Term",
        back_populates="category",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self):
        return f"<Category(id={self.id}, name={self.name})>"


class Term(Base):
    """용어 테이블"""
    __tablename__ = "terms"

    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    category_id = Column(
        Integer,
        ForeignKey("categories.id", ondelete="CASCADE"),
        nullable=False,
        comment="소속 카테고리 ID"
    )
    primary_term = Column(
        String(200),
        nullable=False,
        comment="대표 용어"
    )
    synonyms = Column(
        JSON,
        nullable=False,
        default=list,
        comment="동의어 목록 (JSON 배열)"
    )
    weight = Column(
        Float,
        nullable=False,
        default=1.0,
        comment="중요도 가중치 (0.0 ~ 5.0)"
    )
    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        comment="활성화 상태"
    )
    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    category = relationship("Category", back_populates="terms")

    def __repr__(self):
        return f"<Term(id={self.id}, term={self.primary_term})>"
