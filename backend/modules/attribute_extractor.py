"""
모듈 2: 하이브리드 속성 추출 엔진 (NLP 기반)

도메인 사전과 통계적 기법(TF-IDF)을 융합하여 텍스트의 핵심 키워드와 카테고리를 추출합니다.
- 1차 추출: 메모리 적재된 도메인 사전 + 동의어 매칭
- 2차 추출: TF-IDF 알고리즘으로 신규 키워드 발굴
- 점수 통합: Min-Max 정규화 후 가중 합산
"""
import logging
from typing import List, Dict, Any, Optional
from collections import defaultdict

import numpy as np

logger = logging.getLogger(__name__)


class AttributeExtractor:
    """
    모듈 2: 하이브리드 속성 추출 엔진

    도메인 사전 기반 추출과 TF-IDF 기반 추출을 결합하여
    텍스트에서 핵심 속성(키워드)을 추출합니다.
    """

    def __init__(
        self,
        dictionary_data: Optional[Dict[str, Any]] = None,
        dict_weight: float = 0.6,
        tfidf_weight: float = 0.4,
        tfidf_max_features: int = 5000,
        tfidf_score_threshold: float = 0.1,
    ):
        """
        Args:
            dictionary_data: 도메인 사전 데이터 (categories, terms, stopwords)
            dict_weight: 사전 기반 점수 가중치 (α)
            tfidf_weight: TF-IDF 기반 점수 가중치 (β)
            tfidf_max_features: TF-IDF 최대 피처 수
            tfidf_score_threshold: TF-IDF 유의미 키워드 임계치
        """
        self.dict_weight = dict_weight
        self.tfidf_weight = tfidf_weight
        self.tfidf_max_features = tfidf_max_features
        self.tfidf_score_threshold = tfidf_score_threshold

        # 사전 데이터 초기화
        self._term_lookup: Dict[str, Dict[str, Any]] = {}  # 단어 → 용어 정보
        self._synonym_map: Dict[str, str] = {}  # 동의어 → 대표어
        self._category_map: Dict[int, str] = {}  # 카테고리 ID → 카테고리 경로
        self._stopwords: set = set()

        # TF-IDF 벡터라이저
        self._tfidf_vectorizer = None
        self._tfidf_fitted = False

        if dictionary_data:
            self.load_dictionary(dictionary_data)

        self._init_tfidf()

    def _init_tfidf(self):
        """TF-IDF 벡터라이저 초기화"""
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer

            self._tfidf_vectorizer = TfidfVectorizer(
                max_features=self.tfidf_max_features,
                ngram_range=(1, 2),
                sublinear_tf=True,
                lowercase=False,  # 한국어는 대소문자 무관
                min_df=1,
                max_df=0.95,
            )
            logger.info("TF-IDF 벡터라이저 초기화 완료")
        except ImportError:
            logger.warning("scikit-learn이 설치되지 않았습니다. TF-IDF 추출이 비활성화됩니다.")
            self._tfidf_vectorizer = None

    def load_dictionary(self, dictionary_data: Dict[str, Any]):
        """
        도메인 사전 데이터를 메모리에 적재합니다.

        Args:
            dictionary_data: {
                "categories": [...],
                "terms": [...],
                "stopwords": [...]
            }
        """
        self._term_lookup.clear()
        self._synonym_map.clear()
        self._category_map.clear()

        # 카테고리 경로 맵 구축
        categories = dictionary_data.get("categories", [])
        self._build_category_map(categories)

        # 용어 및 동의어 맵 구축
        terms = dictionary_data.get("terms", [])
        for term_data in terms:
            primary = term_data["primary_term"]
            cat_id = term_data.get("category_id")
            weight = term_data.get("weight", 1.0)
            is_active = term_data.get("is_active", True)
            synonyms = term_data.get("synonyms", [])

            if not is_active:
                continue

            term_info = {
                "primary_term": primary,
                "category_id": cat_id,
                "category_path": self._category_map.get(cat_id, ""),
                "weight": weight,
                "synonyms": synonyms,
            }

            # 대표어 등록
            self._term_lookup[primary] = term_info

            # 동의어 → 대표어 매핑
            for syn in synonyms:
                self._synonym_map[syn] = primary

        # 불용어 로드
        self._stopwords = set(dictionary_data.get("stopwords", []))

        logger.info(
            f"사전 로드 완료: {len(self._term_lookup)}개 용어, "
            f"{len(self._synonym_map)}개 동의어, "
            f"{len(self._category_map)}개 카테고리"
        )

    def _build_category_map(
        self,
        categories: List[Dict],
        parent_path: str = "",
    ):
        """카테고리 트리를 순회하며 ID → 경로 맵 구축"""
        for cat in categories:
            cat_id = cat["id"]
            cat_name = cat["name"]
            full_path = f"{parent_path} > {cat_name}" if parent_path else cat_name
            self._category_map[cat_id] = full_path

            children = cat.get("children", [])
            if children:
                self._build_category_map(children, full_path)

    def extract_by_dictionary(
        self,
        tokens: List[Dict[str, str]],
    ) -> List[Dict[str, Any]]:
        """
        1차 추출: 도메인 사전 및 동의어 매칭

        토큰 목록을 순회하며 사전에 등록된 키워드를 식별하고 가중치를 부여합니다.

        Args:
            tokens: 형태소 분석된 토큰 목록

        Returns:
            사전 기반 추출 속성 목록
        """
        matched: Dict[str, Dict[str, Any]] = {}

        for token in tokens:
            word = token["word"]

            # 대표어 직접 매칭
            if word in self._term_lookup:
                term_info = self._term_lookup[word]
                primary = word
            # 동의어 매칭 → 대표어로 정규화
            elif word in self._synonym_map:
                primary = self._synonym_map[word]
                term_info = self._term_lookup.get(primary)
                if not term_info:
                    continue
            else:
                continue

            if primary in matched:
                # 중복 출현 시 빈도 카운트 증가
                matched[primary]["frequency"] += 1
            else:
                matched[primary] = {
                    "keyword": primary,
                    "category": term_info["category_path"],
                    "weight": term_info["weight"],
                    "frequency": 1,
                    "synonyms": term_info["synonyms"],
                    "source": "dictionary",
                }

        # 점수 계산: weight × log(1 + frequency)
        result = []
        for attr in matched.values():
            score = attr["weight"] * np.log1p(attr["frequency"])
            attr["score"] = round(float(score), 4)
            result.append(attr)

        return sorted(result, key=lambda x: x["score"], reverse=True)

    def extract_by_tfidf(
        self,
        cleaned_text: str,
        tokens: Optional[List[Dict[str, str]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        2차 추출: TF-IDF 기반 신규 키워드 발굴

        사전에 없는 트렌드 키워드를 통계적으로 식별합니다.

        Args:
            cleaned_text: 정제된 텍스트
            tokens: 형태소 분석된 토큰 목록 (단어 추출용)

        Returns:
            TF-IDF 기반 추출 속성 목록
        """
        if self._tfidf_vectorizer is None:
            return []

        if not cleaned_text.strip():
            return []

        # 토큰 기반 텍스트 재구성 (형태소 분석된 단어들만 사용)
        if tokens:
            token_text = " ".join(t["word"] for t in tokens)
        else:
            token_text = cleaned_text

        try:
            # 단일 문서에 대한 TF-IDF 계산
            # (실제 운영 시에는 코퍼스 기반으로 fit 해야 함)
            tfidf_matrix = self._tfidf_vectorizer.fit_transform([token_text])
            feature_names = self._tfidf_vectorizer.get_feature_names_out()
            scores = tfidf_matrix.toarray()[0]

            # 임계치 이상의 키워드 추출
            result = []
            for idx, score in enumerate(scores):
                if score < self.tfidf_score_threshold:
                    continue

                keyword = feature_names[idx]

                # 사전에 이미 있는 키워드는 제외 (중복 방지)
                if keyword in self._term_lookup or keyword in self._synonym_map:
                    continue

                # 불용어 제외
                if keyword in self._stopwords:
                    continue

                result.append({
                    "keyword": keyword,
                    "category": None,
                    "score": round(float(score), 4),
                    "source": "tfidf",
                    "synonyms": [],
                    "weight": 1.0,
                    "frequency": 1,
                })

            return sorted(result, key=lambda x: x["score"], reverse=True)

        except Exception as e:
            logger.warning(f"TF-IDF 추출 중 오류: {e}")
            return []

    def merge_and_score(
        self,
        dict_attrs: List[Dict[str, Any]],
        tfidf_attrs: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        사전 추출 결과와 TF-IDF 추출 결과를 정규화하고 병합합니다.

        - Min-Max 정규화로 스케일 통합
        - 가중 합산: final_score = α × dict_score + β × tfidf_score
        - 중복 키워드 병합

        Args:
            dict_attrs: 사전 기반 추출 결과
            tfidf_attrs: TF-IDF 기반 추출 결과

        Returns:
            정규화 및 병합된 최종 속성 목록
        """
        # 빈 결과 처리
        if not dict_attrs and not tfidf_attrs:
            return []

        # Min-Max 정규화 함수
        def normalize_scores(attrs: List[Dict]) -> List[Dict]:
            if not attrs:
                return attrs
            scores = [a["score"] for a in attrs]
            min_s, max_s = min(scores), max(scores)
            range_s = max_s - min_s if max_s != min_s else 1.0
            for attr in attrs:
                attr["normalized_score"] = (attr["score"] - min_s) / range_s
            return attrs

        # 각각 정규화
        dict_attrs = normalize_scores(dict_attrs)
        tfidf_attrs = normalize_scores(tfidf_attrs)

        # 병합 맵 (keyword → merged attributes)
        merged: Dict[str, Dict[str, Any]] = {}

        # 사전 기반 속성 추가
        for attr in dict_attrs:
            keyword = attr["keyword"]
            merged[keyword] = {
                "keyword": keyword,
                "category": attr.get("category"),
                "score": round(
                    attr.get("normalized_score", 0) * self.dict_weight, 4
                ),
                "source": "dictionary",
                "synonyms": attr.get("synonyms", []),
            }

        # TF-IDF 기반 속성 추가/병합
        for attr in tfidf_attrs:
            keyword = attr["keyword"]
            if keyword in merged:
                # 양쪽에 존재 → 가중 합산
                merged[keyword]["score"] = round(
                    merged[keyword]["score"]
                    + attr.get("normalized_score", 0) * self.tfidf_weight,
                    4,
                )
                merged[keyword]["source"] = "merged"
            else:
                merged[keyword] = {
                    "keyword": keyword,
                    "category": attr.get("category"),
                    "score": round(
                        attr.get("normalized_score", 0) * self.tfidf_weight, 4
                    ),
                    "source": "tfidf",
                    "synonyms": attr.get("synonyms", []),
                }

        # 최종 점수 기준 정렬
        final = sorted(merged.values(), key=lambda x: x["score"], reverse=True)

        return final

    def extract_attributes(
        self,
        preprocessed_data: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """
        전처리된 데이터를 받아 최종 속성 목록을 반환하는 오케스트레이션 함수.

        Args:
            preprocessed_data: TextPreprocessor.process()의 반환값

        Returns:
            정규화된 최종 속성 목록
        """
        tokens = preprocessed_data.get("tokens", [])
        cleaned_text = preprocessed_data.get("cleaned_text", "")

        # 1차: 사전 기반 추출
        dict_attrs = self.extract_by_dictionary(tokens)

        # 2차: TF-IDF 기반 추출
        tfidf_attrs = self.extract_by_tfidf(cleaned_text, tokens)

        # 점수 통합 및 병합
        return self.merge_and_score(dict_attrs, tfidf_attrs)

    def reload_dictionary(self, dictionary_data: Dict[str, Any]):
        """
        사전 데이터를 재로드합니다 (핫 리로딩).
        어드민 대시보드의 '동기화' 기능에서 호출됩니다.
        """
        self.load_dictionary(dictionary_data)
        logger.info("사전 데이터 핫 리로드 완료")

    def get_dictionary_stats(self) -> Dict[str, int]:
        """현재 적재된 사전 통계"""
        return {
            "total_terms": len(self._term_lookup),
            "total_synonyms": len(self._synonym_map),
            "total_categories": len(self._category_map),
            "total_stopwords": len(self._stopwords),
        }
