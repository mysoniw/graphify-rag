#!/bin/bash
# 중복 문서 데모용 샘플 생성
# 사용: bash ingest/create_duplicates.sh

set -e

CORPUS_DIR="$(cd "$(dirname "$0")/.." && pwd)/demo-corpus"
DUP_DIR="$CORPUS_DIR/duplicate-demo"
mkdir -p "$DUP_DIR"

echo "=========================================="
echo " 중복 문서 데모 코퍼스 생성"
echo "=========================================="
echo ""

# 원본 문서 - 인증 모듈 v1
cat > "$DUP_DIR/auth-guide-v1.md" <<'EOF'
---
source_url: https://internal-wiki/auth/v1
captured_at: 2024-05-15
author: 김민호
version: 1.0
---

# 인증 모듈 설계 가이드 v1

## 개요
본 시스템은 OAuth 2.0 기반 인증을 사용합니다.
사용자는 Authorization Code Flow를 통해 액세스 토큰을 획득합니다.

## 토큰 저장
액세스 토큰은 Redis에 저장되며, TTL은 1시간입니다.
리프레시 토큰은 별도로 관리됩니다.

## 구현 모듈
- AuthController: 인증 요청 엔드포인트
- TokenService: 토큰 생성/검증
- RedisTokenStore: 토큰 저장소
EOF

# 유사 주제 - 다른 팀 작성
cat > "$DUP_DIR/sso-architecture.md" <<'EOF'
---
source_url: https://internal-wiki/sso/arch
captured_at: 2024-09-20
author: 박선임
version: 1.0
---

# SSO 인증 시스템 아키텍처

## 개요
SSO 시스템은 OAuth 2.0 Authorization Code Flow를 사용합니다.
사용자는 인증 서버에서 액세스 토큰을 받아 리소스 서버에 접근합니다.

## 토큰 관리
액세스 토큰은 Redis 캐시에 1시간 동안 저장됩니다.
토큰 갱신은 리프레시 토큰으로 수행합니다.

## 주요 컴포넌트
- 인증 컨트롤러 (AuthController)
- 토큰 서비스 (TokenService)
- 토큰 저장소 (Redis 기반)
EOF

# 결제 문서
cat > "$DUP_DIR/payment-api.md" <<'EOF'
---
source_url: https://internal-wiki/payment
captured_at: 2025-01-10
author: 이결제
version: 2.0
---

# 결제 API 연동 가이드

## 지원 결제 수단
- 신용카드 (VISA, MasterCard, AMEX)
- 계좌이체
- 간편결제 (카카오페이, 네이버페이, 토스)

## API 엔드포인트
- POST /api/payment/charge
- POST /api/payment/refund
- GET /api/payment/status/{orderId}

## 결제 흐름
1. 결제 요청 수신
2. 결제 수단 검증
3. 외부 PG사 호출
4. 결과 수신 및 저장
EOF

# 결제 유사 문서
cat > "$DUP_DIR/billing-integration.md" <<'EOF'
---
source_url: https://internal-wiki/billing
captured_at: 2025-03-05
author: 최결제
version: 1.0
---

# 빌링 시스템 통합 가이드

## 결제 수단
지원하는 결제 수단은 다음과 같습니다:
- 신용카드 3사 (비자, 마스터, 아멕스)
- 계좌 이체
- 간편 결제 (카카오페이, 네이버페이)

## REST API
- POST /api/billing/charge (결제 요청)
- POST /api/billing/refund (환불 요청)
- GET /api/billing/status (상태 조회)

## 처리 순서
1. 빌링 요청 접수
2. 결제 수단 확인
3. 외부 결제사 연동
4. 응답 처리
EOF

# 구버전 인증 문서 (deprecated 시나리오 B용)
cat > "$DUP_DIR/auth-guide-v0-old.md" <<'EOF'
---
source_url: https://internal-wiki/auth/v0
captured_at: 2022-03-10
author: 김민호
version: 0.5
status: deprecated
---

# (구버전) 인증 모듈 설계 가이드 v0.5

## 인증 방식
본 시스템은 HTTP Basic Authentication을 사용합니다.
아이디와 패스워드를 Base64로 인코딩하여 전송합니다.

## 구현
WebSecurityConfigurerAdapter를 상속받아 설정합니다.

## 주의
Basic Auth는 HTTPS 위에서만 사용하십시오.
EOF

# 기술 스택 메타 문서 (시나리오 C용)
cat > "$DUP_DIR/tech-stack.md" <<'EOF'
---
source_url: https://internal-wiki/tech-stack
captured_at: 2025-04-01
author: 박CTO
version: 2025-Q2
---

# 사내 기술 스택 현황 2025 Q2

## 백엔드
- Spring Boot 3.2.1 (주력)
- Spring Boot 2.7.18 (레거시 5개 프로젝트)
- Oracle 19c
- Redis 7.2

## 프론트엔드
- Vue 3.4 + Vite 5
- Pinia 2.1
- Axios 1.6

## 빌드·배포
- Gradle 8.5
- Docker 24
- Kubernetes 1.28

## 주요 라이브러리
- log4j 2.22.1 (CVE-2021-44228 대응 후 버전)
- Jackson 2.16
- Lombok 1.18.30
EOF

echo "▸ 생성된 파일:"
ls -la "$DUP_DIR"
echo ""

echo "=========================================="
echo " 완료 - 6개 데모 문서 생성됨"
echo "=========================================="
echo ""
echo "예상 탐지 결과:"
echo "  - auth-guide-v1.md ↔ sso-architecture.md (시나리오 A: 중복 후보)"
echo "  - payment-api.md ↔ billing-integration.md (시나리오 A: 중복 후보)"
echo "  - auth-guide-v0-old.md (시나리오 B: deprecated 버전)"
echo "  - tech-stack.md (시나리오 C: 기술 자산 메타)"
echo ""
echo "다음 단계:"
echo "  cd $DUP_DIR && graphify ."
echo ""
