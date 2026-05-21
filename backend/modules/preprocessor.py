"""
모듈 1: 텍스트 전처리 및 형태소 분석 파이프라인

입력된 텍스트의 노이즈를 제거하고 분석 가능한 최소 단위로 분해하는 기반 모듈입니다.
- 정규표현식 기반 HTML 태그 제거 및 PII 데이터 마스킹
- KoNLPy(Okt) 기반 형태소 분석 및 품사 태깅
- 불용어 제거 및 유효 품사 필터링
"""
import re
import time
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


# ─── PII 마스킹 패턴 정의 ───────────────────────────────────

PII_PATTERNS = {
    "rrn": {
        "pattern": re.compile(r"(\d{6})\s*[-–]\s*([1-4])\d{6}"),
        "replacement": r"\1-\2******",
        "description": "주민등록번호",
    },
    "phone": {
        "pattern": re.compile(r"(0[1-9][0-9]?)\s*[-.)]\s*(\d{3,4})\s*[-.)]\s*(\d{4})"),
        "replacement": r"\1-\2-****",
        "description": "전화번호",
    },
    "email": {
        "pattern": re.compile(
            r"([a-zA-Z0-9._%+-]{1,3})[a-zA-Z0-9._%+-]*@([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})"
        ),
        "replacement": r"\1***@\2",
        "description": "이메일",
    },
    "card": {
        "pattern": re.compile(r"(\d{4})\s*[-]\s*(\d{4})\s*[-]\s*(\d{4})\s*[-]\s*(\d{4})"),
        "replacement": r"\1-****-****-\4",
        "description": "카드번호",
    },
    "passport": {
        "pattern": re.compile(r"([a-zA-Z]{1,2})\d{8}"),
        "replacement": r"\1********",
        "description": "여권번호",
    },
    "drivers_license": {
        "pattern": re.compile(r"(\d{2})-(\d{2})-(\d{6})-(\d{2})"),
        "replacement": r"\1-\2-******-**",
        "description": "운전면허번호",
    },
    "bank_account": {
        "pattern": re.compile(r"(\d{3,6})-(\d{2,6})-(\d{4,6})"),
        "replacement": r"\1-******-\3",
        "description": "계좌번호",
    },
}

# HTML 태그 패턴
HTML_TAG_PATTERN = re.compile(r"<[^>]+>")

# URL 패턴
URL_PATTERN = re.compile(
    r"https?://[^\s<>\"']+|www\.[^\s<>\"']+"
)

# 반복 특수문자 축소 (3회 이상 → 1회)
REPEATED_SPECIAL_PATTERN = re.compile(r"([^\w\s])\1{2,}")

# 연속 공백 정규화
MULTI_SPACE_PATTERN = re.compile(r"\s+")


# ─── 기본 한국어 불용어 ──────────────────────────────────────

DEFAULT_STOPWORDS = {
    "이", "그", "저", "것", "수", "들", "등", "및",
    "의", "가", "을", "를", "에", "와", "과", "도",
    "는", "은", "로", "으로", "에서", "부터", "까지",
    "하다", "되다", "있다", "없다", "않다", "이다",
    "그리고", "그러나", "하지만", "또는", "또한",
    "때문", "위해", "통해", "대해", "관한",
}

# 유효 품사 태그 (Okt 기준)
VALID_POS_TAGS = {"Noun", "Verb", "Adjective", "Adverb"}


class TextPreprocessor:
    """
    모듈 1: 텍스트 정제 및 형태소 분석 파이프라인

    KoNLPy Okt를 사용하며, KoNLPy가 설치되지 않은 환경에서는
    기본 정규표현식 기반 폴백 토크나이저를 사용합니다.
    """

    def __init__(
        self,
        stopwords: Optional[set] = None,
        valid_pos_tags: Optional[set] = None,
        use_stemming: bool = True,
    ):
        self.stopwords = stopwords or DEFAULT_STOPWORDS
        self.valid_pos_tags = valid_pos_tags or VALID_POS_TAGS
        self.use_stemming = use_stemming
        self._tagger = None
        self._tagger_type = "fallback"
        self._init_tagger()

    def _init_tagger(self):
        """형태소 분석기 초기화 (Okt 우선, 폴백으로 regex 사용)"""
        try:
            from konlpy.tag import Okt
            self._tagger = Okt()
            self._tagger_type = "okt"
            logger.info("KoNLPy Okt 형태소 분석기 초기화 성공")
        except ImportError:
            logger.warning(
                "KoNLPy가 설치되지 않았습니다. "
                "정규표현식 기반 폴백 토크나이저를 사용합니다. "
                "정확한 형태소 분석을 위해 KoNLPy를 설치하세요: pip install konlpy"
            )
            self._tagger = None
            self._tagger_type = "fallback"
        except Exception as e:
            logger.warning(
                f"KoNLPy 초기화 실패 ({e}). 폴백 토크나이저를 사용합니다."
            )
            self._tagger = None
            self._tagger_type = "fallback"

    def clean_text(self, raw_text: str) -> str:
        """
        텍스트 정제: HTML 태그, PII, 특수문자, URL 제거 및 마스킹

        Args:
            raw_text: 원본 텍스트

        Returns:
            정제된 텍스트
        """
        if not raw_text or not raw_text.strip():
            return ""

        cleaned = raw_text

        # 1. HTML 태그 제거
        cleaned = HTML_TAG_PATTERN.sub(" ", cleaned)

        # 2. URL 제거
        cleaned = URL_PATTERN.sub(" ", cleaned)

        # 3. PII 마스킹 (순서 중요: 주민번호 → 카드 → 계좌 → 전화 → 이메일 → 기타)
        for name, config in PII_PATTERNS.items():
            cleaned = config["pattern"].sub(config["replacement"], cleaned)

        # 4. 반복 특수문자 축소 (!!!!! → !)
        cleaned = REPEATED_SPECIAL_PATTERN.sub(r"\1", cleaned)

        # 5. 연속 공백 정규화
        cleaned = MULTI_SPACE_PATTERN.sub(" ", cleaned)

        return cleaned.strip()

    def tokenize(self, cleaned_text: str) -> List[Dict[str, str]]:
        """
        형태소 분석: 정제된 텍스트를 토큰화하고 품사를 태깅합니다.

        Args:
            cleaned_text: 정제된 텍스트

        Returns:
            토큰 목록: [{"word": "배송", "pos": "Noun"}, ...]
        """
        if not cleaned_text or not cleaned_text.strip():
            return []

        if self._tagger_type == "okt" and self._tagger is not None:
            return self._tokenize_okt(cleaned_text)
        else:
            return self._tokenize_fallback(cleaned_text)

    def _tokenize_okt(self, text: str) -> List[Dict[str, str]]:
        """KoNLPy Okt를 사용한 형태소 분석"""
        pos_result = self._tagger.pos(text, stem=self.use_stemming, norm=True)

        tokens = []
        for word, pos in pos_result:
            # 유효 품사 필터링
            if pos not in self.valid_pos_tags:
                continue
            # 불용어 제거
            if word in self.stopwords:
                continue
            # 1글자 단어 제외 (노이즈 감소)
            if len(word) < 2 and pos == "Noun":
                continue
            tokens.append({"word": word, "pos": pos})

        return tokens

    def _tokenize_fallback(self, text: str) -> List[Dict[str, str]]:
        """
        KoNLPy 없을 때 사용하는 정규표현식 기반 폴백 토크나이저.
        한글 단어를 추출하고 명사로 태깅합니다 (정확도는 제한적).
        """
        # 한글 2글자 이상 단어 추출
        korean_words = re.findall(r"[가-힣]{2,}", text)

        tokens = []
        for word in korean_words:
            if word in self.stopwords:
                continue
            tokens.append({"word": word, "pos": "Noun"})

        return tokens

    def process(self, raw_text: str) -> Dict[str, Any]:
        """
        전처리 파이프라인 실행: 정제 → 형태소 분석 → 결과 반환

        Args:
            raw_text: 원본 텍스트

        Returns:
            전처리 결과 딕셔너리
        """
        start_time = time.time()

        cleaned_text = self.clean_text(raw_text)
        tokens = self.tokenize(cleaned_text)

        processing_time_ms = int((time.time() - start_time) * 1000)

        return {
            "raw_text": raw_text,
            "cleaned_text": cleaned_text,
            "tokens": tokens,
            "token_count": len(tokens),
            "processing_time_ms": processing_time_ms,
            "tagger_type": self._tagger_type,
        }

    def get_words_only(self, tokens: List[Dict[str, str]]) -> List[str]:
        """토큰 목록에서 단어만 추출"""
        return [t["word"] for t in tokens]

    def get_nouns(self, tokens: List[Dict[str, str]]) -> List[str]:
        """토큰 목록에서 명사만 추출"""
        return [t["word"] for t in tokens if t["pos"] == "Noun"]
