# graphify-rag

지식 그래프 기반 사내 AI 플랫폼 구축을 위한 분석·기획·구현 자료 저장소입니다.

2026년 하반기 예산 확보를 위한 제안서 준비 및 M1 MacBook Pro 기반 PoC 실행 환경을 함께 제공합니다.

---

## 문서 구성

### 분석·기술 (Analysis)
| 문서 | 내용 | 대상 독자 |
|------|------|-----------|
| [docs/graphify-as-graphrag.md](docs/graphify-as-graphrag.md) | graphify를 폐쇄망 GraphRAG로 활용하는 기술 분석 | 기술 리드, AI 인프라팀 |
| [docs/redis-cache-integration.md](docs/redis-cache-integration.md) | Redis 캐시 기반 실시간성 확보 + Spring Boot 연동 가이드 | 백엔드 엔지니어 |

### 사업·제안 (Business Case)
| 문서 | 내용 | 대상 독자 |
|------|------|-----------|
| [docs/proposal-draft.md](docs/proposal-draft.md) | 예산 획득을 위한 경영진용 제안서 초안 | 경영진, 예산 심사자 |
| [docs/business-case.md](docs/business-case.md) | 문제 정의, 손실 비용 정량화, ROI 계산 | 재무팀, 경영진 |
| [docs/use-cases.md](docs/use-cases.md) | 3가지 핵심 활용 시나리오 상세 | 기획자, 사용자 대표 |

### 구현·PoC (Implementation)
| 문서 | 내용 | 대상 독자 |
|------|------|-----------|
| [docs/poc-quickstart.md](docs/poc-quickstart.md) | M1 MacBook Pro 1일 PoC 구축 가이드 | 엔지니어 (실무자) |
| [scripts/poc-quickstart/](scripts/poc-quickstart/) | 실행 가능한 자동화 스크립트 패키지 | 엔지니어 (실무자) |

---

## 빠른 시작

### 1. 정보 파악 (읽기)
```
1. README.md (현재 문서)
2. docs/proposal-draft.md         전체 맥락 파악 (요약 + 로드맵)
3. docs/use-cases.md              활용 시나리오 이해
4. docs/business-case.md          투자 가치 검증
5. docs/graphify-as-graphrag.md   기술적 타당성 확인
```

### 2. PoC 실행 (손으로 체험)
```bash
cd scripts/poc-quickstart

bash setup/check_env.sh             # 환경 점검
bash setup/install_all.sh           # 전체 설치
bash setup/verify_install.sh        # 검증
bash ingest/prepare_corpus.sh       # 샘플 코퍼스 준비
bash ingest/create_duplicates.sh    # 중복 문서 데모용 생성
cd demo-corpus/duplicate-demo && graphify . && cd -

python queries/find_duplicates.py    # 시나리오 A 데모
python queries/version_filter.py     # 시나리오 B 데모
python queries/tech_stack_query.py   # 시나리오 C 데모
```

### 3. 경영진 보고 준비
- `docs/poc-quickstart.md` → 섹션 6 "데모 영상 제작" 체크리스트 참조
- 스크린샷 10장 + 5분 영상 확보
- 제안서는 `docs/proposal-draft.md` 기반으로 경영진용 발표자료 구성

---

## 핵심 메시지

> **지식을 파일이 아닌 관계로 저장하면, 중복·버전·의존성 문제는 쿼리로 답할 수 있다.**

### 세 가지 핵심 가치
1. **중복 문서 자동 탐지** — 같은 주제를 여러 부서가 중복 작성하는 낭비 제거
2. **문서 최신성 자동 관리** — AI가 구버전 정보를 답변에 섞지 않음
3. **기술 자산 통합 관리** — 전사 라이브러리·버전 관계를 즉시 조회

### 왜 지금인가
- 사내 AI 데이터 전수조사가 이미 진행 중
- 하반기 예산 심사 전까지 PoC 확보 가능
- 국내 경쟁사 대비 선도 도입 가능

### 예상 투자 및 효과
| 항목 | 규모 |
|------|------|
| 3년 누적 투자 | 약 6억원 |
| 연간 절감 가치 (보수적) | 약 5억원 |
| 손익분기점 | 3년차 |
| 5년 누적 순이익 | 약 16.6억원 |

---

## 권장 사용 흐름

```
     ┌──────────────────────────────────────────┐
     │ 상반기 (지금 ~ 6월)                       │
     │                                           │
     │  1. README.md (1시간)                     │
     │     ↓                                     │
     │  2. docs/poc-quickstart.md 실행 (1일)     │
     │     ↓                                     │
     │  3. 스크린샷·영상 확보                     │
     │     ↓                                     │
     │  4. docs/proposal-draft.md 검토·조정      │
     │     ↓                                     │
     │  5. 사내 설문조사 실시                     │
     │     ↓                                     │
     │  6. 파일럿 후보팀 비공식 접촉              │
     └──────────────────────────────────────────┘
                        │
                        ▼
     ┌──────────────────────────────────────────┐
     │ 하반기 (7월 ~ 12월)                      │
     │                                           │
     │  7. 제안서 경영진 피드백 반영              │
     │     ↓                                     │
     │  8. business-case.md 수치 실측 갱신       │
     │     ↓                                     │
     │  9. 정식 예산 신청                        │
     │     ↓                                     │
     │  10. 심사·조정·승인                        │
     └──────────────────────────────────────────┘
                        │
                        ▼
     ┌──────────────────────────────────────────┐
     │ 익년 Q1 - Phase 1 착수                   │
     └──────────────────────────────────────────┘
```

---

## 디렉토리 구조

```
graphify-rag/
├── README.md                           (현재 문서)
├── docs/
│   ├── graphify-as-graphrag.md         기술 분석
│   ├── redis-cache-integration.md      Redis 통합 구현
│   ├── proposal-draft.md               경영진용 제안서
│   ├── business-case.md                ROI·비즈니스 케이스
│   ├── use-cases.md                    3가지 시나리오 상세
│   └── poc-quickstart.md               PoC 구축 가이드
└── scripts/
    └── poc-quickstart/
        ├── README.md                   스크립트 사용 가이드
        ├── setup/
        │   ├── check_env.sh            환경 점검
        │   ├── install_all.sh          전체 설치
        │   └── verify_install.sh       설치 검증
        ├── ingest/
        │   ├── prepare_corpus.sh       샘플 코퍼스 준비
        │   └── create_duplicates.sh    중복 문서 생성
        ├── queries/
        │   ├── find_duplicates.py      시나리오 A 쿼리
        │   ├── version_filter.py       시나리오 B 쿼리
        │   └── tech_stack_query.py     시나리오 C 쿼리
        └── demo-corpus/                (자동 생성됨)
```

---

## 기여 및 업데이트

### 수치 정확도 제고
현재 문서의 ROI 수치는 추정값입니다. 다음 단계에서 정확도를 높일 수 있습니다.

1. 사내 설문조사 (`business-case.md` 섹션 7 참조)
2. PoC 실측 수치로 대체
3. 파일럿 종료 후 실제 효과 기반 갱신

### 시나리오 확장
`use-cases.md` 섹션 6에 향후 추가 가능한 시나리오가 정리되어 있습니다.

---

## 참고 자료

- graphify 공식 저장소: https://github.com/safishamsi/graphify
- Microsoft GraphRAG 논문 (2024): "From Local to Global: A Graph RAG Approach to Query-Focused Summarization"
- Ollama: https://ollama.com
