# AGV 텍스트 분석 시스템 (Text Analysis System)

텍스트 전처리, 속성 추출, 감성 분석을 수행하는 풀스택 분석 플랫폼입니다.

## 시스템 구조

```
┌─────────────────────────────────────────────────────────┐
│  모듈 5: Next.js 어드민 대시보드 (프론트엔드)            │
│  - 사전 관리 (카테고리 트리, 용어 CRUD)                  │
│  - 분석 테스트 (텍스트 입력 → 결과 시각화)               │
└────────────────────────┬────────────────────────────────┘
                         │ REST API
┌────────────────────────▼────────────────────────────────┐
│  모듈 4: FastAPI 비동기 REST API                         │
│  - POST /api/v1/analyze/submit                          │
│  - GET  /api/v1/analyze/result/{id}                     │
│  - 사전 관리 CRUD + 메모리 동기화                        │
├─────────────────────────────────────────────────────────┤
│  모듈 1: 전처리        │ 모듈 2: 속성 추출               │
│  - HTML/PII 마스킹     │ - 사전 기반 + TF-IDF            │
│  - KoNLPy 형태소 분석  │ - 점수 정규화/병합              │
├────────────────────────┼────────────────────────────────┤
│  모듈 3: XGBoost 감성 분석                               │
│  - TF-IDF + 파생 피처  │  - Optuna 하이퍼파라미터 튜닝   │
│  - 다중 클래스 분류    │  - 규칙 기반 폴백               │
└─────────────────────────────────────────────────────────┘
```

## 기술 스택

| 계층 | 기술 |
|------|------|
| Backend | Python 3.10+, FastAPI, SQLAlchemy 2.0, SQLite |
| NLP | KoNLPy (Okt), scikit-learn (TF-IDF) |
| ML | XGBoost, Optuna |
| Frontend | Next.js 15+, Tailwind CSS v4, TypeScript |

## 시작하기

### 1. 백엔드 설정

```bash
cd backend

# 가상환경 생성 및 활성화
python -m venv venv
venv\Scripts\activate  # Windows

# 의존성 설치
pip install -r requirements.txt

# KoNLPy 사용 시 Java JDK 설치 필요 (JAVA_HOME 환경변수 설정)
# 미설치 시 정규표현식 기반 폴백 토크나이저가 동작합니다.

# 서버 실행
uvicorn main:app --reload --port 8000
```

서버가 시작되면 http://localhost:8000/docs 에서 Swagger API 문서를 확인할 수 있습니다.

### 2. (선택) 감성 분석 모델 학습

```bash
cd backend

# 기본 학습 (샘플 데이터)
python -m ml.trainer

# Optuna 하이퍼파라미터 자동 튜닝 포함
python -m ml.trainer --optuna
```

학습 없이도 규칙 기반 감성 분석이 동작합니다.

### 3. 프론트엔드 설정

```bash
cd frontend

# 의존성 설치
npm install

# 개발 서버 실행
npm run dev
```

http://localhost:3000 에서 어드민 대시보드에 접속합니다.

## API 명세 요약

### 분석 API

| Method | Endpoint | 설명 |
|--------|----------|------|
| POST | `/api/v1/analyze/submit` | 텍스트 분석 요청 (비동기) |
| GET | `/api/v1/analyze/result/{id}` | 분석 결과 조회 |
| GET | `/api/v1/analyze/history` | 분석 이력 목록 |

### 사전 관리 API

| Method | Endpoint | 설명 |
|--------|----------|------|
| GET | `/api/v1/dictionary/categories` | 카테고리 트리 조회 |
| POST | `/api/v1/dictionary/categories` | 카테고리 생성 |
| PUT/DELETE | `/api/v1/dictionary/categories/{id}` | 카테고리 수정/삭제 |
| GET | `/api/v1/dictionary/terms` | 용어 목록 (검색/필터/페이지네이션) |
| POST/PUT/DELETE | `/api/v1/dictionary/terms/{id}` | 용어 CRUD |
| POST | `/api/v1/dictionary/upload-csv` | CSV 대량 업로드 |
| POST | `/api/v1/dictionary/sync` | 메모리 동기화 |

## 프로젝트 구조

```
TA/
├── backend/
│   ├── main.py              # FastAPI 앱 엔트리포인트
│   ├── config.py             # 환경 설정
│   ├── database.py           # DB 연결 관리
│   ├── models/               # SQLAlchemy ORM 모델
│   ├── schemas/              # Pydantic 스키마
│   ├── modules/              # 핵심 분석 모듈 (1~3)
│   ├── routers/              # API 라우터 (모듈 4)
│   ├── services/             # 비즈니스 로직 계층
│   ├── ml/                   # ML 학습 파이프라인
│   └── data/                 # 초기 데이터
├── frontend/                 # Next.js 어드민 대시보드 (모듈 5)
└── README.md
```
