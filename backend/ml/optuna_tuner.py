"""
Optuna 하이퍼파라미터 자동 튜닝 모듈

XGBoost 감성 분석 모델의 최적 하이퍼파라미터를 탐색합니다.
- 트리 깊이, 학습률, 추정기 수 등 주요 파라미터 탐색
- 교차 검증 F1-Macro 스코어 최대화
"""
import logging
from typing import Dict, Any

import numpy as np

logger = logging.getLogger(__name__)


def run_optuna_tuning(
    features: np.ndarray,
    labels: np.ndarray,
    n_trials: int = 50,
    cv_folds: int = 3,
) -> Dict[str, Any]:
    """
    Optuna를 사용한 XGBoost 하이퍼파라미터 자동 튜닝

    Args:
        features: 피처 매트릭스 (n_samples, n_features)
        labels: 레이블 배열 (n_samples,)
        n_trials: 탐색 시행 횟수
        cv_folds: 교차 검증 폴드 수

    Returns:
        최적 하이퍼파라미터 딕셔너리
    """
    import optuna
    import xgboost as xgb
    from sklearn.model_selection import cross_val_score

    # Optuna 로깅 수준 조정
    optuna.logging.set_verbosity(optuna.logging.WARNING)

    def objective(trial: optuna.Trial) -> float:
        """Optuna 목적 함수"""
        param = {
            "max_depth": trial.suggest_int("max_depth", 3, 9),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
            "n_estimators": trial.suggest_int("n_estimators", 100, 1000, step=50),
            "subsample": trial.suggest_float("subsample", 0.5, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.5, 1.0),
            "min_child_weight": trial.suggest_int("min_child_weight", 1, 10),
            "reg_alpha": trial.suggest_float("reg_alpha", 1e-3, 10.0, log=True),
            "reg_lambda": trial.suggest_float("reg_lambda", 1e-3, 10.0, log=True),
            "gamma": trial.suggest_float("gamma", 0.0, 5.0),
        }

        model = xgb.XGBClassifier(
            **param,
            objective="multi:softprob",
            num_class=3,
            eval_metric="mlogloss",
            use_label_encoder=False,
            random_state=42,
        )

        score = cross_val_score(
            model,
            features,
            labels,
            cv=cv_folds,
            scoring="f1_macro",
        ).mean()

        return score

    # Study 생성 및 최적화
    study = optuna.create_study(
        direction="maximize",
        study_name="xgb_sentiment_tuning",
    )

    print(f"Optuna 튜닝 시작 (n_trials={n_trials}, cv_folds={cv_folds})")
    study.optimize(
        objective,
        n_trials=n_trials,
        show_progress_bar=True,
    )

    # 결과 출력
    best_trial = study.best_trial
    print(f"\n최적 F1-Macro 스코어: {best_trial.value:.4f}")
    print("최적 하이퍼파라미터:")
    for key, value in best_trial.params.items():
        print(f"  {key}: {value}")

    return best_trial.params
