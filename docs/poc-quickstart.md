# PoC 퀵스타트 — M1 MacBook Pro 기준 실제 구축 가이드

> 본 문서는 M1 MacBook Pro 환경에서 **1일 안에** 작동하는 graphify + Redis PoC를 구축하는 단계별 가이드입니다. 제안서·비즈니스 케이스의 근거가 되는 데모 스크린샷과 영상 확보를 목표로 합니다.

문서 버전: v0.1 (초안)
작성일: 2026-04-20

---

## 0. 개요

### 0-1. 본 PoC의 목적
- 임원진에게 "이미 작동하는 시스템"을 시연하여 제안의 신뢰도 확보
- 정량 수치(처리 시간, 응답 속도, 토큰 절감률)의 실측 근거 확보
- Phase 1 착수 전 기술 실현 가능성 사전 검증

### 0-2. 달성 목표
- 공개 오픈소스 리포 1개를 지식 그래프로 변환
- Redis 캐시 기반 쿼리 API 구축
- 3가지 시나리오 중 시나리오 A(중복 문서 탐지) 데모
- 경영진 발표용 스크린샷 10장 + 데모 영상 5분 확보

### 0-3. 필요 시간
- 설치·환경 구성: 2~3시간
- 그래프 빌드 (샘플 리포 기준): 30분~1시간
- Spring Boot 연동: 2~3시간
- 데모 준비: 1~2시간
- **총 합계: 6~9시간 (1일 내 완료 가능)**

### 0-4. 필요 장비
- M1 MacBook Pro (16GB RAM 이상 권장, 8GB도 가능하나 제약 있음)
- 저장 공간 30GB 이상 여유
- 안정적 인터넷 (초기 모델 다운로드 약 10~15GB)

---

## 1. 사전 준비

### 1-1. 필수 소프트웨어 확인

아래 스크립트로 현재 환경을 점검합니다.

```bash
# check_env.sh
#!/bin/bash

echo "=== 환경 점검 ==="
echo "macOS 버전: $(sw_vers -productVersion)"
echo "아키텍처: $(uname -m)"
echo "메모리: $(sysctl hw.memsize | awk '{print $2/1024/1024/1024 " GB"}')"
echo "여유 공간: $(df -h / | tail -1 | awk '{print $4}')"
echo ""
echo "=== 필수 도구 ==="
for cmd in brew git python3 docker; do
    if command -v $cmd &>/dev/null; then
        echo "✓ $cmd: $($cmd --version 2>&1 | head -1)"
    else
        echo "✗ $cmd: 미설치"
    fi
done
```

### 1-2. Homebrew 설치 (미설치 시)

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

### 1-3. 메모리별 권장 구성

| M1 MacBook Pro | 권장 LLM | 동시 실행 가능 |
|----------------|----------|:--------------:|
| 8GB | Llama 3.2 3B만 | Redis + graphify 단독 |
| 16GB | Qwen2.5-Coder 7B | Redis + graphify + Spring Boot 동시 가능 |
| 32GB | Qwen2.5-Coder 14B | 본격 PoC 가능 |
| 64GB+ | Qwen2.5-Coder 32B | 프로덕션 유사 품질 |

---

## 2. 설치 — Step by Step

### 2-1. 기본 도구 설치

```bash
# Redis (Homebrew 네이티브 설치 - Docker보다 가벼움)
brew install redis
brew services start redis

# 동작 확인
redis-cli ping
# 기대 출력: PONG

# Python (pyenv 권장)
brew install pyenv
echo 'eval "$(pyenv init -)"' >> ~/.zshrc
source ~/.zshrc
pyenv install 3.10.13
pyenv global 3.10.13

# graphify 설치
pip install graphifyy

# 선택: 오피스 문서 지원
pip install 'graphifyy[office]'

# 선택: 영상 전사 지원
pip install 'graphifyy[video]'

# 확인
graphify --help | head -3
```

### 2-2. Ollama 및 LLM 모델 설치

```bash
# Ollama 설치
brew install ollama
brew services start ollama

# M1 Pro 16GB 권장 조합
ollama pull qwen2.5-coder:7b
ollama pull llama3.2:3b

# 동작 확인
ollama list
ollama run qwen2.5-coder:7b "Hello, are you working?"
# 응답 확인 후 /bye 로 종료
```

### 2-3. JDK 21 (Spring Boot 연동용)

```bash
brew install openjdk@21

# PATH 설정
echo 'export PATH="/opt/homebrew/opt/openjdk@21/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc

# 확인
java -version
# 기대: openjdk version "21"
```

### 2-4. graphify의 LLM 엔드포인트 전환

graphify는 기본적으로 Anthropic Claude API를 사용하지만, Ollama의 OpenAI 호환 엔드포인트로 전환할 수 있습니다. **Phase 1 PoC에서는 외부 Claude API를 그대로 써도 됩니다** (비용 몇천원 수준). 사내망 PoC는 Phase 2 이후 고려하십시오.

**외부 Claude API 사용 (기본 권장)**:
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

**Ollama 사용 (폐쇄망 실험용)**:
```bash
export OPENAI_BASE_URL="http://localhost:11434/v1"
export OPENAI_API_KEY="ollama"
# graphify fork가 OpenAI 엔드포인트 지원하도록 수정 필요 (Phase 2 작업)
```

---

## 3. 첫 번째 데모 — 오픈소스 리포 그래프화

### 3-1. 샘플 코퍼스 준비

회사에서 많이 쓰는 프레임워크를 선택하면 데모 효과가 좋습니다.

```bash
# 작업 디렉토리
mkdir -p ~/poc/graphify-demo
cd ~/poc/graphify-demo

# 샘플 리포 (규모가 적당하고 유명한 것)
# Spring PetClinic - Spring Boot 공식 샘플
git clone --depth 1 https://github.com/spring-projects/spring-petclinic.git

# 또는 더 작은 규모로 시작
git clone --depth 1 https://github.com/FastAPI/fastapi-sample.git
```

### 3-2. graphify 실행

```bash
cd ~/poc/graphify-demo/spring-petclinic

# 첫 실행
graphify .

# 예상 소요 시간 (M1 Pro 16GB 기준)
# - 코드 파일 AST: 10~30초
# - 문서 LLM 추출: 2~5분
# - 클러스터링: 5초
# - 총 소요: 3~6분
```

### 3-3. 출력물 확인

```bash
ls graphify-out/
# graph.html          ← 브라우저에서 열어보기
# graph.json          ← 영속 그래프
# GRAPH_REPORT.md     ← 감사 보고서
# cache/              ← SHA256 캐시

# 인터랙티브 그래프 열기
open graphify-out/graph.html

# 보고서 읽기
cat graphify-out/GRAPH_REPORT.md | head -100
```

### 3-4. 스크린샷 확보 (제안서용)

다음 화면을 캡처하여 제안서에 사용합니다.

1. `graph.html` 전체 그래프 뷰 — "우리의 문서가 이렇게 연결되어 있습니다"
2. 커뮤니티별 필터 뷰 — "주제별로 자동 분류됩니다"
3. 갓 노드 하이라이트 — "핵심 개념이 자동 식별됩니다"
4. `GRAPH_REPORT.md`의 "의외의 연결" 섹션 — "숨어 있던 관계 발견"
5. `graph.json` 일부 — "표준 형식으로 저장됩니다"

### 3-5. 쿼리 데모

```bash
graphify query "How does the authentication work in this project?"

# 예상 출력:
# Traversal: BFS | Start: [AuthenticationConfig, SecurityConfig] | 12 nodes
#   NODE AuthenticationConfig [src=src/main/java/... loc=42]
#   NODE SecurityConfig [src=src/main/java/... loc=18]
#   EDGE AuthenticationConfig --uses [EXTRACTED]--> PasswordEncoder
#   ...
```

이 출력도 스크린샷 확보 대상입니다.

---

## 4. 두 번째 데모 — 중복 문서 탐지 (시나리오 A)

### 4-1. 의도적 중복 문서 준비

실제 사내 상황을 시뮬레이션하기 위해 일부 중복 문서를 인위적으로 생성합니다.

```bash
mkdir -p ~/poc/graphify-demo/corpus
cd ~/poc/graphify-demo/corpus

# 원본 문서
cat > auth-guide-v1.md <<'EOF'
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
리프레시 토큰은 별도로 관리합니다.

## 구현 모듈
- AuthController: 인증 요청 엔드포인트
- TokenService: 토큰 생성/검증
- RedisTokenStore: 토큰 저장소
EOF

# 유사하지만 다른 팀이 작성한 문서
cat > sso-architecture.md <<'EOF'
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

# 명백히 다른 주제 문서
cat > payment-api.md <<'EOF'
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
POST /api/payment/charge
POST /api/payment/refund
GET /api/payment/status/{orderId}
EOF

# 결제 관련 유사 문서
cat > billing-integration.md <<'EOF'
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
EOF
```

### 4-2. 그래프 빌드

```bash
cd ~/poc/graphify-demo/corpus
graphify .

# graph.json 확인
jq '.nodes | length' graphify-out/graph.json
jq '.links | length' graphify-out/graph.json
```

### 4-3. 의미 유사도 쿼리

```bash
# 인증 관련 문서 탐색
graphify query "authentication system design"

# 결제 관련 문서 탐색
graphify query "payment integration"
```

### 4-4. 유사도 분석 스크립트 실행

아래 Python 스크립트를 `scripts/poc-quickstart/queries/find_duplicates.py`로 저장하여 실행합니다.

```bash
python scripts/poc-quickstart/queries/find_duplicates.py
```

출력 예시:
```
중복 의심 문서 쌍:
  1. auth-guide-v1.md ↔ sso-architecture.md
     유사도: 0.85
     공통 개념: OAuth 2.0, Authorization Code Flow, Redis, Access Token

  2. payment-api.md ↔ billing-integration.md
     유사도: 0.78
     공통 개념: 결제 수단, REST API, 환불
```

**이 출력이 시나리오 A의 핵심 데모입니다.**

---

## 5. 세 번째 데모 — Redis 캐시 연동

### 5-1. Spring Boot 프로젝트 생성

```bash
cd ~/poc
curl https://start.spring.io/starter.tgz \
  -d dependencies=web,data-redis,cache \
  -d javaVersion=21 \
  -d type=gradle-project \
  -d groupId=com.example \
  -d artifactId=graphify-demo \
  -o starter.tgz

mkdir graphify-spring-demo
tar xzf starter.tgz -C graphify-spring-demo
cd graphify-spring-demo
```

### 5-2. 코드 작성

`src/main/resources/application.yml`:
```yaml
spring:
  data:
    redis:
      host: localhost
      port: 6379
  cache:
    type: redis
    redis:
      time-to-live: 3600000
      key-prefix: "graphify:"

graphify:
  binary: /Users/$USER/.pyenv/versions/3.10.13/bin/graphify
  graph-path: /Users/$USER/poc/graphify-demo/corpus/graphify-out/graph.json
```

`GraphifyDemoApplication.java`:
```java
package com.example.graphify_demo;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cache.annotation.EnableCaching;

@SpringBootApplication
@EnableCaching
public class GraphifyDemoApplication {
    public static void main(String[] args) {
        SpringApplication.run(GraphifyDemoApplication.class, args);
    }
}
```

`QueryService.java`:
```java
package com.example.graphify_demo;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.stereotype.Service;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.stream.Collectors;

@Service
public class QueryService {

    @Value("${graphify.binary}")
    private String graphifyBinary;

    @Value("${graphify.graph-path}")
    private String graphPath;

    @Cacheable(value = "query", key = "#question")
    public String query(String question) {
        try {
            long start = System.currentTimeMillis();

            ProcessBuilder pb = new ProcessBuilder(
                graphifyBinary, "query", question,
                "--graph", graphPath,
                "--budget", "1500"
            );
            pb.redirectErrorStream(true);
            Process proc = pb.start();

            String output = new BufferedReader(new InputStreamReader(proc.getInputStream()))
                .lines()
                .collect(Collectors.joining("\n"));

            proc.waitFor();
            long elapsed = System.currentTimeMillis() - start;
            return "[소요시간 " + elapsed + "ms]\n" + output;
        } catch (Exception e) {
            return "오류: " + e.getMessage();
        }
    }
}
```

`QueryController.java`:
```java
package com.example.graphify_demo;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
public class QueryController {

    private final QueryService service;

    public QueryController(QueryService service) {
        this.service = service;
    }

    @GetMapping("/query")
    public Map<String, String> query(@RequestParam String q) {
        return Map.of("question", q, "answer", service.query(q));
    }
}
```

### 5-3. 실행 및 테스트

```bash
./gradlew bootRun

# 다른 터미널에서
# 첫 번째 쿼리 (캐시 MISS)
time curl "http://localhost:8080/query?q=authentication%20flow"
# 예상: 2~5초

# 두 번째 쿼리 (캐시 HIT)
time curl "http://localhost:8080/query?q=authentication%20flow"
# 예상: 20~100ms
```

### 5-4. Redis 캐시 확인

```bash
redis-cli KEYS "graphify:*"
redis-cli GET "graphify:query::authentication flow"
```

**캐시 MISS vs HIT의 응답 시간 차이가 핵심 데모 지표입니다.**

---

## 6. 데모 영상 제작

### 6-1. 화면 녹화 준비

```bash
# QuickTime Player 또는 Screen Recording 사용
# 또는 OBS Studio 설치
brew install --cask obs
```

### 6-2. 영상 구성 (5분 분량)

| 시간 | 내용 | 화면 |
|:----:|------|------|
| 0:00~0:30 | 도입부 (문제 제기) | 슬라이드: "흩어진 지식" |
| 0:30~1:00 | graphify 실행 시연 | 터미널: `graphify .` |
| 1:00~2:00 | HTML 그래프 뷰 탐색 | 브라우저: graph.html |
| 2:00~3:00 | GRAPH_REPORT.md 하이라이트 | 에디터: 보고서 읽기 |
| 3:00~4:00 | 중복 문서 탐지 데모 | 터미널: find_duplicates.py |
| 4:00~4:30 | Redis 캐시 HIT vs MISS | 터미널: curl 비교 |
| 4:30~5:00 | 결론 및 다음 단계 | 슬라이드: 로드맵 |

### 6-3. 스크린샷 체크리스트

제안서 및 발표용으로 다음 10장을 확보하십시오.

- [ ] graph.html 전체 뷰 (줌 아웃)
- [ ] graph.html 커뮤니티 필터 상태
- [ ] graph.html 갓 노드 하이라이트
- [ ] GRAPH_REPORT.md 목차
- [ ] GRAPH_REPORT.md "의외의 연결" 섹션
- [ ] 중복 탐지 스크립트 출력
- [ ] 쿼리 응답 예시 (터미널)
- [ ] Redis 캐시 HIT 응답 시간
- [ ] graph.json 구조 (IntelliJ/VSCode JSON 뷰)
- [ ] 전체 아키텍처 다이어그램 (slides에서 생성)

---

## 7. 트러블슈팅

### 7-1. graphify 설치 오류

```
ERROR: Failed building wheel for ... tree-sitter ...
```
해결: `pip install --upgrade pip setuptools wheel` 후 재시도

### 7-2. Ollama 모델 다운로드 느림

공식 서버에서 직접 pull. 회사망일 경우 사내 미러 고려.
```bash
ollama pull qwen2.5-coder:7b --verbose
```

### 7-3. Redis 연결 실패

```bash
brew services list | grep redis
# 'started' 상태인지 확인

brew services restart redis
redis-cli ping
```

### 7-4. Spring Boot ProcessBuilder에서 graphify 찾지 못함

application.yml의 `graphify.binary`에 **절대 경로**를 명시하십시오. `which graphify`로 확인.

### 7-5. M1 8GB RAM에서 OOM

- Qwen2.5-Coder 7B 대신 `llama3.2:3b` 또는 `qwen2.5:3b` 사용
- 또는 Spring Boot 없이 graphify CLI 단독 데모로 진행

### 7-6. 한글 파일명 깨짐

Terminal에서 한글 파일을 다룰 때 `LANG=ko_KR.UTF-8` 설정. graphify는 UTF-8 기본 지원.

---

## 8. 다음 단계 — PoC 이후

### 8-1. PoC 결과 정리
- 실측 수치 문서화 (처리 시간, 응답 시간, 토큰 수)
- 실패한 케이스 기록 (향후 개선 영역)
- 소요된 총 비용 (Claude API 사용 시)

### 8-2. 경영진 보고 자료 제작
- 5분 데모 영상
- 스크린샷 10장
- 수치 표 (캐시 HIT/MISS, 처리량)
- Phase 1 상세 계획

### 8-3. 사내 파일럿 팀 접촉
- 자발적 참여 의향 있는 팀 1개 섭외
- 해당 팀의 코드·문서로 2차 PoC
- 사용자 피드백 수집

### 8-4. 제안서 정식 제출
- `proposal-draft.md`의 수치를 PoC 실측으로 업데이트
- `business-case.md`의 가정을 사내 설문으로 검증
- 임원진 발표 일정 확보

---

## 9. 체크리스트 — PoC 완료 조건

### 최소 완료 조건 (필수)
- [ ] graphify 설치 및 작동 확인
- [ ] Redis 설치 및 작동 확인
- [ ] 샘플 리포 하나의 graph.json 생성 완료
- [ ] graph.html 브라우저 표시 확인
- [ ] GRAPH_REPORT.md 생성 확인
- [ ] 쿼리 응답 확인 (최소 3개 질문)

### 권장 완료 조건 (경영진 보고용)
- [ ] 중복 문서 탐지 스크립트 작동
- [ ] Spring Boot + Redis 캐시 통합
- [ ] 캐시 HIT vs MISS 수치 확보
- [ ] 스크린샷 10장 확보
- [ ] 데모 영상 5분 녹화

### 고급 완료 조건 (선택)
- [ ] Ollama 기반 폐쇄망 모드 시연
- [ ] 2개 이상 리포 통합 그래프
- [ ] Obsidian 볼트 내보내기
- [ ] MCP 서버 실행 및 외부 에이전트 연동

---

## 10. 스크립트 패키지 사용법

본 문서에서 설명한 모든 스크립트는 `scripts/poc-quickstart/` 디렉토리에 준비되어 있습니다.

### 10-1. 디렉토리 구조

```
scripts/poc-quickstart/
├── README.md                  스크립트 사용 가이드
├── setup/
│   ├── check_env.sh           환경 점검
│   ├── install_all.sh         전체 설치 자동화
│   └── verify_install.sh      설치 후 검증
├── ingest/
│   ├── prepare_corpus.sh      샘플 코퍼스 준비
│   └── create_duplicates.sh   중복 문서 생성 (데모용)
├── queries/
│   ├── find_duplicates.py     시나리오 A - 중복 탐지
│   ├── version_filter.py      시나리오 B - 버전 필터링
│   └── tech_stack_query.py    시나리오 C - 기술 자산 쿼리
└── demo-corpus/
    └── (샘플 문서들 자동 생성됨)
```

### 10-2. 원클릭 실행

```bash
cd scripts/poc-quickstart
bash setup/install_all.sh        # 1단계: 전체 설치
bash setup/verify_install.sh     # 2단계: 설치 검증
bash ingest/prepare_corpus.sh    # 3단계: 코퍼스 준비
bash ingest/create_duplicates.sh # 4단계: 중복 문서 생성
graphify demo-corpus/            # 5단계: 그래프 빌드
python queries/find_duplicates.py # 6단계: 중복 탐지 실행
```

---

## 부록 — 자주 묻는 질문 (FAQ)

### Q1. PoC에 얼마나 비용이 듭니까?
A. Claude API 사용 시 샘플 규모(50~100 파일)에서 **5,000원 이하**. Ollama 로컬 사용 시 **0원** (전기 요금 제외).

### Q2. M1 대신 인텔 Mac으로도 가능합니까?
A. 가능하나 느립니다. 메모리 16GB 이상 권장. Ollama는 인텔 Mac에서 MPS 가속이 없어 체감 속도가 2~3배 느립니다.

### Q3. Windows에서는?
A. 가능하나 본 가이드는 macOS 기준입니다. WSL2 환경에서 유사하게 진행 가능.

### Q4. 회사 폐쇄망에서 PoC를 돌릴 수 있습니까?
A. 가능하나 추가 작업 필요. 외부 pip install, git clone이 제한되므로 사내 미러 또는 오프라인 설치 패키지 구성 필요. **PoC는 개인 MacBook에서 먼저 진행하고 결과물로 사내 승인을 받은 후 사내망 이전을 추천합니다.**

### Q5. PoC 결과를 누구에게 보여주면 좋습니까?
A. 순서대로:
1. 팀장 (실무 공감)
2. 팀 선배 개발자 (기술적 검증)
3. 부서장 (예산 권한 인지)
4. CTO/임원 (전사 전략 판단)
5. 공식 제안서 제출
