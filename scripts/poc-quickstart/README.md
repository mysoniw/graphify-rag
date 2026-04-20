# PoC Quickstart 스크립트 패키지

M1 MacBook Pro에서 graphify + Redis PoC를 1일 안에 완성하는 자동화 스크립트 모음입니다.

## 사용 순서

```bash
# 1. 환경 점검
bash setup/check_env.sh

# 2. 전체 설치 (약 20분)
bash setup/install_all.sh

# 3. 설치 검증
bash setup/verify_install.sh

# 4. 샘플 코퍼스 준비
bash ingest/prepare_corpus.sh

# 5. 중복 문서 데모용 코퍼스 생성
bash ingest/create_duplicates.sh

# 6. 그래프 빌드
cd demo-corpus && graphify . && cd ..

# 7. 쿼리 실행
python queries/find_duplicates.py
python queries/version_filter.py
python queries/tech_stack_query.py
```

## 디렉토리 설명

- `setup/` — 환경 구성 및 검증 스크립트
- `ingest/` — 샘플 데이터 및 코퍼스 준비
- `queries/` — 3가지 시나리오 쿼리 스크립트
- `demo-corpus/` — 생성된 샘플 문서 저장 위치

## 상세 가이드

전체 PoC 절차는 `../../docs/poc-quickstart.md`를 참조하십시오.
