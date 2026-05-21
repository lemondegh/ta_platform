"""
XGBoost 감성 분석 모델 학습 파이프라인

샘플 데이터를 사용하여 TF-IDF + XGBoost 모델을 학습하고 저장합니다.
"""
import sys
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import joblib

# 프로젝트 루트를 path에 추가
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules.preprocessor import TextPreprocessor
from modules.sentiment_analyzer import (
    LABEL_REVERSE_MAP,
    LABEL_MAP,
    SentimentAnalyzer,
)

logger = logging.getLogger(__name__)

# ─── 경로 설정 ───────────────────────────────────────────

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = Path(__file__).resolve().parent / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODEL_DIR / "sentiment_model.json"
VECTORIZER_PATH = MODEL_DIR / "tfidf_vectorizer.joblib"
TRAINING_DATA_PATH = DATA_DIR / "sample_training.csv"


def load_training_data(csv_path: Path = TRAINING_DATA_PATH) -> pd.DataFrame:
    """학습 데이터 CSV 로드"""
    if not csv_path.exists():
        raise FileNotFoundError(f"학습 데이터 파일이 없습니다: {csv_path}")

    df = pd.read_csv(csv_path)
    print(f"학습 데이터 로드: {len(df)}개 샘플")
    print(f"레이블 분포:\n{df['label'].value_counts()}")
    return df


def preprocess_texts(
    df: pd.DataFrame,
    preprocessor: TextPreprocessor,
) -> tuple:
    """텍스트 전처리 및 피처 추출"""
    preprocessed_list = []
    for text in df["text"]:
        result = preprocessor.process(text)
        preprocessed_list.append(result)

    # 토큰화된 텍스트 (TF-IDF 입력용)
    token_texts = [
        " ".join(r["tokens"][i]["word"] for i in range(len(r["tokens"])))
        for r in preprocessed_list
    ]

    # 레이블 인코딩
    labels = df["label"].map(LABEL_REVERSE_MAP).values

    return preprocessed_list, token_texts, labels


def build_features(
    preprocessed_list: list,
    token_texts: list,
    fit_vectorizer: bool = True,
) -> tuple:
    """TF-IDF 벡터 + 수작업 피처 결합"""
    from sklearn.feature_extraction.text import TfidfVectorizer

    # TF-IDF 벡터화
    vectorizer = TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2),
        sublinear_tf=True,
        lowercase=False,
    )

    if fit_vectorizer:
        tfidf_matrix = vectorizer.fit_transform(token_texts).toarray()
    else:
        tfidf_matrix = vectorizer.transform(token_texts).toarray()

    # 수작업 피처
    analyzer = SentimentAnalyzer()  # 피처 엔지니어링 함수만 사용
    handcrafted_features = []
    for p_data in preprocessed_list:
        text = p_data.get("cleaned_text", "")
        tokens = p_data.get("tokens", [])
        hf = analyzer._build_handcrafted_features(text, tokens)
        handcrafted_features.append(hf)

    handcrafted_matrix = np.array(handcrafted_features)

    # 결합
    features = np.hstack([tfidf_matrix, handcrafted_matrix])
    print(f"피처 매트릭스 크기: {features.shape}")

    return features, vectorizer


def train_model(
    features: np.ndarray,
    labels: np.ndarray,
    use_optuna: bool = False,
    n_trials: int = 30,
) -> "xgb.XGBClassifier":
    """XGBoost 모델 학습"""
    import xgboost as xgb
    from sklearn.model_selection import cross_val_score

    if use_optuna:
        print("\n=== Optuna 하이퍼파라미터 튜닝 시작 ===")
        from ml.optuna_tuner import run_optuna_tuning

        best_params = run_optuna_tuning(features, labels, n_trials=n_trials)
        model = xgb.XGBClassifier(
            **best_params,
            objective="multi:softprob",
            num_class=3,
            eval_metric="mlogloss",
            use_label_encoder=False,
        )
    else:
        model = xgb.XGBClassifier(
            objective="multi:softprob",
            num_class=3,
            eval_metric="mlogloss",
            use_label_encoder=False,
            max_depth=5,
            learning_rate=0.1,
            n_estimators=200,
            subsample=0.8,
            colsample_bytree=0.8,
        )

    # Cross-validation 평가
    cv_scores = cross_val_score(
        model, features, labels, cv=3, scoring="f1_macro"
    )
    print(f"\n교차 검증 F1-Macro: {cv_scores.mean():.4f} (±{cv_scores.std():.4f})")

    # 전체 데이터로 학습
    model.fit(features, labels)
    print("모델 학습 완료")

    return model


def save_model(model, vectorizer, model_path=MODEL_PATH, vec_path=VECTORIZER_PATH):
    """모델 및 벡터라이저 저장"""
    model.save_model(str(model_path))
    joblib.dump(vectorizer, str(vec_path))
    print(f"모델 저장: {model_path}")
    print(f"벡터라이저 저장: {vec_path}")


def main():
    """학습 파이프라인 메인 함수"""
    print("=" * 60)
    print("XGBoost 감성 분석 모델 학습 파이프라인")
    print("=" * 60)

    # 1. 데이터 로드
    df = load_training_data()

    # 2. 전처리
    preprocessor = TextPreprocessor()
    preprocessed_list, token_texts, labels = preprocess_texts(df, preprocessor)
    print(f"\n전처리 완료: {len(preprocessed_list)}개 문서")

    # 3. 피처 구축
    features, vectorizer = build_features(preprocessed_list, token_texts)

    # 4. 모델 학습
    use_optuna = "--optuna" in sys.argv
    model = train_model(features, labels, use_optuna=use_optuna)

    # 5. 저장
    save_model(model, vectorizer)

    # 6. 샘플 추론 테스트
    print("\n=== 샘플 추론 테스트 ===")
    test_texts = [
        "이 제품 정말 좋아요! 품질이 최고입니다.",
        "배송이 느리고 포장이 엉망이었습니다.",
        "보통입니다. 나쁘지는 않아요.",
    ]

    for text in test_texts:
        p_data = preprocessor.process(text)
        token_text = " ".join(t["word"] for t in p_data["tokens"])
        tfidf_vec = vectorizer.transform([token_text]).toarray()
        analyzer = SentimentAnalyzer()
        hf = analyzer._build_handcrafted_features(
            p_data["cleaned_text"], p_data["tokens"]
        )
        feat = np.hstack([tfidf_vec[0], hf]).reshape(1, -1)
        probs = model.predict_proba(feat)[0]
        pred_idx = int(np.argmax(probs))
        print(
            f"  '{text[:30]}...' → {LABEL_MAP[pred_idx]} "
            f"(신뢰도: {probs[pred_idx]:.2%})"
        )

    print("\n학습 파이프라인 완료!")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
