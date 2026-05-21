"""API 라우터 패키지"""
from routers.analysis import router as analysis_router
from routers.dictionary import router as dictionary_router

__all__ = ["analysis_router", "dictionary_router"]
