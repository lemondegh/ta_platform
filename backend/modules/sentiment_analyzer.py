"""
모듈 3: XGBoost 감성 분석 모델

추출된 속성을 기준으로 문맥의 긍정, 부정, 중립을 빠르고 정확하게 분류합니다.
- TF-IDF 벡터 + 부정어/메타 피처 기반 피처 엔지니어링
- 다중 클래스 분류(Multi-class) XGBoost 모델
- 학습된 모델 로드 및 추론, 레이블과 확률값 동시 반환
"""
import re
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)

# ─── 한국어 부정어 및 감성 사전 ──────────────────────────────

NEGATION_WORDS = {
    "안", "못", "없다", "아니", "아닌", "않다", "않은", "없는",
    "못하다", "안되다", "불가", "미", "비",
}

POSITIVE_WORDS = {
    "좋다", "좋은", "좋아", "훌륭", "만족", "최고", "추천",
    "편리", "감동", "예쁘다", "깔끔", "빠르다", "친절",
    "우수", "뛰어나다", "합리적", "저렴", "튼튼",
}

NEGATIVE_WORDS = {
    "나쁘다", "별로", "실망", "불만", "최악", "비싸다",
    "느리다", "불량", "고장", "파손", "엉망", "불편",
    "불친절", "지연", "분실", "화나다",
}

LABEL_MAP = {0: "positive", 1: "negative", 2: "neutral"}
LABEL_REVERSE_MAP = {"positive": 0, "negative": 1, "neutral": 2}


class SentimentAnalyzer:
    """
    모듈 3: XGBoost 기반 감성 분석기

    TF-IDF 벡터와 수작업 피처를 결합한 피처 엔지니어링으로
    다중 클래스 감성 분류를 수행합니다.
    """

    def __init__(
        self,
        model_path: Optional[str] = None,
        vectorizer_path: Optional[str] = None,
    ):
        """
        Args:
            model_path: 학습된 XGBoost 모델 파일 경로
            vectorizer_path: 학습된 TF-IDF 벡터라이저 파일 경로
        """
        self._model = None
        self._vectorizer = None
        self._is_ready = False

        if model_path and Path(model_path).exists():
            self._load_model(model_path, vectorizer_path)
        else:
            logger.info(
                "사전 학습된 모델이 없습니다. "
                "규칙 기반 감성 분석을 사용합니다. "
                "ml/trainer.py를 실행하여 모델을 학습하세요."
            )

    def _load_model(self, model_path: str, vectorizer_path: Optional[str]):
        """학습된 모델 및 벡터라이저 로드"""
        try:
            import xgboost as xgb
            import joblib

            self._model = xgb.XGBClassifier()
            self._model.load_model(model_path)

            if vectorizer_path and Path(vectorizer_path).exists():
                self._vectorizer = joblib.load(vectorizer_path)

            self._is_ready = True
            logger.info(f"감성 분석 모델 로드 완료: {model_path}")
        except Exception as e:
            logger.warning(f"모델 로드 실패: {e}. 규칙 기반 모드로 동작합니다.")
            self._is_ready = False

    # ─── 피처 엔지니어링 ────────────────────────────────────

    def _count_negations(self, tokens: List[Dict[str, str]]) -> int:
        """부정어 출현 횟수 계산"""
        return sum(1 for t in tokens if t["word"] in NEGATION_WORDS)

    def _count_positive_words(self, tokens: List[Dict[str, str]]) -> int:
        """긍정어 출현 횟수"""
        return sum(1 for t in tokens if t["word"] in POSITIVE_WORDS)

    def _count_negative_words(self, tokens: List[Dict[str, str]]) -> int:
        """부정어(감성) 출현 횟수"""
        return sum(1 for t in tokens if t["word"] in NEGATIVE_WORDS)

    def _calc_exclamation_score(self, text: str) -> float:
        """감탄 부호 점수 (!, ? 비율)"""
        if not text:
            return 0.0
        excl_count = text.count("!") + text.count("?")
        return min(excl_count / max(len(text), 1) * 100, 5.0)

    def _calc_text_length_features(
        self,
        text: str,
        tokens: List[Dict[str, str]],
    ) -> Dict[str, float]:
        """텍스트 길이 기반 메타 피처"""
        char_len = len(text)
        token_count = len(tokens)
        avg_token_len = (
            np.mean([len(t["word"]) for t in tokens]) if tokens else 0
        )
        return {
            "char_length": float(char_len),
            "token_count": float(token_count),
            "avg_token_length": float(avg_token_len),
            "token_density": float(token_count / max(char_len, 1) * 100),
        }

    def _build_handcrafted_features(
        self,
        text: str,
        tokens: List[Dict[str, str]],
    ) -> np.ndarray:
        """수작업 파생 피처 벡터 생성"""
        negation_count = self._count_negations(tokens)
        positive_count = self._count_positive_words(tokens)
        negative_count = self._count_negative_words(tokens)
        excl_score = self._calc_exclamation_score(text)
        length_feats = self._calc_text_length_features(text, tokens)

        return np.array([
            negation_count,
            positive_count,
            negative_count,
            excl_score,
            length_feats["char_length"],
            length_feats["token_count"],
            length_feats["avg_token_length"],
            length_feats["token_density"],
        ])

    def _build_features(
        self,
        text: str,
        tokens: List[Dict[str, str]],
    ) -> np.ndarray:
        """
        TF-IDF 벡터 + 수작업 피처를 결합한 최종 피처 벡터

        Returns:
            (1, n_features) 형태의 numpy 배열
        """
        # 수작업 피처
        handcrafted = self._build_handcrafted_features(text, tokens)

        if self._vectorizer is not None:
            # TF-IDF 벡터
            token_text = " ".join(t["word"] for t in tokens)
            tfidf_vec = self._vectorizer.transform([token_text]).toarray()[0]
            # 결합
            combined = np.concatenate([tfidf_vec, handcrafted])
        else:
            combined = handcrafted

        return combined.reshape(1, -1)

    # ─── 추론 ──────────────────────────────────────────────

    def predict(
        self,
        preprocessed_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        감성 분석 실행

        Args:
            preprocessed_data: TextPreprocessor.process()의 반환값

        Returns:
            {
                "label": "positive",
                "confidence": 0.87,
                "probabilities": {"positive": 0.87, "negative": 0.08, "neutral": 0.05}
            }
        """
        tokens = preprocessed_data.get("tokens", [])
        cleaned_text = preprocessed_data.get("cleaned_text", "")

        if not tokens:
            return {
                "label": "neutral",
                "confidence": 0.0,
                "probabilities": {"positive": 0.0, "negative": 0.0, "neutral": 1.0},
            }

        if self._is_ready and self._model is not None:
            return self._predict_ml(cleaned_text, tokens)
        else:
            return self._predict_rule_based(cleaned_text, tokens)

    def _predict_ml(
        self,
        text: str,
        tokens: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """XGBoost 모델 기반 추론"""
        try:
            features = self._build_features(text, tokens)
            probabilities = self._model.predict_proba(features)[0]

            pred_idx = int(np.argmax(probabilities))
            label = LABEL_MAP.get(pred_idx, "neutral")
            confidence = float(probabilities[pred_idx])

            return {
                "label": label,
                "confidence": round(confidence, 4),
                "probabilities": {
                    LABEL_MAP[i]: round(float(p), 4)
                    for i, p in enumerate(probabilities)
                },
            }
        except Exception as e:
            logger.error(f"ML 추론 실패: {e}. 규칙 기반으로 폴백합니다.")
            return self._predict_rule_based(text, tokens)

    def _predict_rule_based(
        self,
        text: str,
        tokens: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """
        규칙 기반 감성 분석 (모델 미학습 시 폴백)

        긍정어/부정어 비율과 부정 문맥 처리를 통해 감성을 판별합니다.
        """
        pos_count = self._count_positive_words(tokens)
        neg_count = self._count_negative_words(tokens)
        negation_count = self._count_negations(tokens)

        # 부정어가 긍정어 앞에 있으면 감성 반전
        # (간소화된 로직: 부정어 수만큼 긍정 감소)
        adjusted_pos = max(0, pos_count - negation_count * 0.5)
        adjusted_neg = neg_count + negation_count * 0.3

        total = adjusted_pos + adjusted_neg
        if total == 0:
            return {
                "label": "neutral",
                "confidence": 0.5,
                "probabilities": {"positive": 0.2, "negative": 0.2, "neutral": 0.6},
            }

        pos_ratio = adjusted_pos / total
        neg_ratio = adjusted_neg / total

        if pos_ratio > 0.6:
            label = "positive"
            confidence = min(0.5 + pos_ratio * 0.4, 0.95)
            probs = {
                "positive": round(confidence, 4),
                "negative": round((1 - confidence) * 0.4, 4),
                "neutral": round((1 - confidence) * 0.6, 4),
            }
        elif neg_ratio > 0.6:
            label = "negative"
            confidence = min(0.5 + neg_ratio * 0.4, 0.95)
            probs = {
                "positive": round((1 - confidence) * 0.4, 4),
                "negative": round(confidence, 4),
                "neutral": round((1 - confidence) * 0.6, 4),
            }
        else:
            label = "neutral"
            confidence = 0.5
            probs = {
                "positive": round(pos_ratio * 0.4, 4),
                "negative": round(neg_ratio * 0.4, 4),
                "neutral": round(0.6 - abs(pos_ratio - neg_ratio) * 0.2, 4),
            }

        return {
            "label": label,
            "confidence": round(confidence, 4),
            "probabilities": probs,
        }

    @property
    def is_model_loaded(self) -> bool:
        """ML 모델 로드 여부"""
        return self._is_ready
