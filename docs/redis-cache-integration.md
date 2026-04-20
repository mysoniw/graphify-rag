# graphify + Redis 캐시 통합 가이드

> 기존 사내 인프라(Spring Boot + Redis)를 활용한 graphify 실시간성 확보 방안. 신규 시스템 도입 없이 즉시 적용 가능합니다.

작성일: 2026-04-20
대상: Spring Boot + Oracle + Redis 스택 운영팀
전제: Redis 4.0+ (Streams 지원), Spring Boot 3.x, JDK 17+

---

## 1. 도입 배경

graphify는 배치 지향 도구이므로 실시간 이벤트 반영에 약점이 있습니다. 그러나 사내 환경에는 이미 Redis가 배포되어 있으므로, **Lambda Architecture 같은 복잡한 추가 시스템 없이** Redis를 캐시 계층으로 활용하여 근실시간(5~15분 지연) 운영을 달성할 수 있습니다.

본 문서는 다음을 목표로 합니다.

- 추가 인프라 도입 없이 Redis만으로 graphify 실시간성 개선
- Spring Boot Cache 추상화를 활용한 최소 코드 변경
- 1주차에 즉시 체감되는 효과 확보
- M1 MacBook Pro 환경에서 PoC 수행 가능

---

## 2. Redis의 세 가지 역할

| 역할 | 자료구조 | 도입 우선순위 | 효과 |
|------|----------|:-------------:|------|
| A. 쿼리 결과 캐시 | String + TTL | 1순위 | 반복 질의 응답속도 개선 |
| B. 이벤트 버퍼 | Streams | 2순위 | 실시간 수집 → 주기 반영 |
| C. 핫 데이터 캐시 | Hash + Sorted Set | 3순위 (선택) | 최근 이벤트 즉시 검색 |

처음에는 **A + B만으로 시작**하시기를 권장합니다. 대부분의 요구는 이 두 가지로 해결됩니다.

---

## 3. 최소 구성 아키텍처

```
이벤트 소스                    Redis                     graphify
┌─────────────┐           ┌──────────────┐           ┌──────────────┐
│ Slack/Jira/ │──ingest──►│ Streams      │──flush───►│ ./raw/       │
│ Git/Email   │           │ events:in    │  15분 배치 │              │
└─────────────┘           │              │           │ --update 실행 │
                          │ Hash         │           │              │
                          │ event:<id>   │           │ graph.json   │
                          └──────┬───────┘           └──────┬───────┘
                                 │                          │
                                 │  ┌────────────────┐      │
                                 └─►│ 쿼리 캐시       │◄─────┘
                                    │ query:v<n>:*    │
                                    │ TTL 1시간       │
                                    └────────┬───────┘
                                             ▼
                                      사용자 · 에이전트
```

---

## 4. Redis 키 설계

### 4-1. 이벤트 버퍼 (Streams)

```
# 이벤트 수집
XADD events:inbound MAXLEN ~ 10000 * source slack user minho text "..."
XADD events:inbound MAXLEN ~ 10000 * source jira issue PROJ-123 status done

# 15분 배치가 일괄 읽어감
XRANGE events:inbound - + COUNT 500

# 처리 완료된 ID 이전까지 트림
XTRIM events:inbound MINID <last_processed_id>
```

`MAXLEN ~ 10000`은 약 1만 건 상한을 부여하여 Redis 메모리 폭주를 방지합니다.

### 4-2. 쿼리 결과 캐시 (String + TTL + 버전 키)

```
# 현재 그래프 버전 조회
GET graphify:version   # 예: "42"

# 질문 해시 기반 캐시 읽기/쓰기
GET  query:v42:<sha256(question)>
SET  query:v42:<sha256(question)>  "<json>"  EX 3600

# --update 완료 시 버전 증가
INCR graphify:version
```

**버전 키 방식의 장점**: DEL `query:*` 같은 블로킹 연산 없이 O(1)로 전체 캐시 무효화를 달성합니다. 기존 항목은 TTL 만료로 자연 소멸됩니다.

### 4-3. 핫 데이터 캐시 (선택적 확장)

```
HSET event:ev_20260420_001 source slack text "..." captured_at "..."
ZADD events:recent <timestamp> ev_20260420_001
ZREMRANGEBYSCORE events:recent -inf <48시간전_timestamp>
```

핫 캐시는 "최근 48시간 이벤트 검색"이 필요한 경우에만 도입하십시오. 대부분의 PoC에서는 불필요합니다.

---

## 5. Spring Boot 연동 — 실제 코드

### 5-1. 의존성 (`build.gradle`)

```gradle
dependencies {
    implementation 'org.springframework.boot:spring-boot-starter-data-redis'
    implementation 'org.springframework.boot:spring-boot-starter-cache'
    implementation 'org.springframework.boot:spring-boot-starter-web'
    implementation 'com.fasterxml.jackson.core:jackson-databind'
}
```

### 5-2. 설정 (`application.yml`)

```yaml
spring:
  data:
    redis:
      host: ${REDIS_HOST:localhost}
      port: ${REDIS_PORT:6379}
      timeout: 2000ms
      lettuce:
        pool:
          max-active: 20
          max-idle: 10
          min-idle: 2

  cache:
    type: redis
    redis:
      time-to-live: 3600000   # 1시간
      cache-null-values: false
      key-prefix: "graphify:"

graphify:
  raw-dir: ./raw
  binary-path: /usr/local/bin/graphify
  flush-interval-minutes: 15
  flush-min-events: 10
```

### 5-3. Redis 설정 빈

```java
package com.example.graphify.config;

import com.fasterxml.jackson.annotation.JsonAutoDetect;
import com.fasterxml.jackson.annotation.PropertyAccessor;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.cache.annotation.EnableCaching;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.redis.connection.RedisConnectionFactory;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.serializer.GenericJackson2JsonRedisSerializer;

@Configuration
@EnableCaching
public class RedisConfig {

    @Bean
    public StringRedisTemplate stringRedisTemplate(RedisConnectionFactory cf) {
        return new StringRedisTemplate(cf);
    }

    @Bean
    public GenericJackson2JsonRedisSerializer jsonSerializer() {
        ObjectMapper om = new ObjectMapper();
        om.setVisibility(PropertyAccessor.ALL, JsonAutoDetect.Visibility.ANY);
        return new GenericJackson2JsonRedisSerializer(om);
    }
}
```

### 5-4. 이벤트 수집 서비스

```java
package com.example.graphify.ingest;

import lombok.RequiredArgsConstructor;
import org.springframework.data.redis.connection.stream.MapRecord;
import org.springframework.data.redis.connection.stream.StreamRecords;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.HashMap;
import java.util.Map;

@Service
@RequiredArgsConstructor
public class GraphEventCollector {

    private static final String STREAM_KEY = "events:inbound";
    private final StringRedisTemplate redis;

    public String ingest(String source, Map<String, String> payload) {
        Map<String, String> event = new HashMap<>(payload);
        event.put("source", source);
        event.put("captured_at", Instant.now().toString());

        MapRecord<String, String, String> record =
            StreamRecords.string(event).withStreamKey(STREAM_KEY);

        return redis.opsForStream().add(record).getValue();
    }
}
```

### 5-5. Webhook 엔드포인트

```java
package com.example.graphify.ingest;

import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/webhook")
@RequiredArgsConstructor
public class GraphWebhookController {

    private final GraphEventCollector collector;

    @PostMapping("/slack")
    public Map<String, String> slack(@RequestBody Map<String, String> body) {
        String id = collector.ingest("slack", body);
        return Map.of("accepted", id);
    }

    @PostMapping("/jira")
    public Map<String, String> jira(@RequestBody Map<String, String> body) {
        String id = collector.ingest("jira", body);
        return Map.of("accepted", id);
    }

    @PostMapping("/git")
    public Map<String, String> git(@RequestBody Map<String, String> body) {
        String id = collector.ingest("git", body);
        return Map.of("accepted", id);
    }
}
```

### 5-6. 쿼리 서비스 (Spring Cache 추상화 활용)

```java
package com.example.graphify.query;

import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.List;
import java.util.Objects;

@Service
@RequiredArgsConstructor
public class GraphQueryService {

    private final StringRedisTemplate redis;
    private final ObjectMapper objectMapper;

    @Value("${graphify.binary-path}")
    private String graphifyBin;

    private static final String VERSION_KEY = "graphify:version";

    @Cacheable(
        cacheNames = "graphify:query",
        key = "T(com.example.graphify.query.GraphQueryService).versionedKey(@stringRedisTemplate, #question)",
        unless = "#result == null"
    )
    public GraphAnswer query(String question) {
        return executeGraphify(question);
    }

    private GraphAnswer executeGraphify(String question) {
        try {
            ProcessBuilder pb = new ProcessBuilder(
                graphifyBin, "query", question, "--budget", "2000"
            );
            pb.redirectErrorStream(true);
            Process proc = pb.start();
            String output = new String(proc.getInputStream().readAllBytes(), StandardCharsets.UTF_8);
            proc.waitFor();
            return new GraphAnswer(question, output, System.currentTimeMillis());
        } catch (IOException | InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new RuntimeException("graphify query 실패", e);
        }
    }

    public static String versionedKey(StringRedisTemplate redis, String question) {
        String version = Objects.requireNonNullElse(redis.opsForValue().get(VERSION_KEY), "0");
        return "v" + version + ":" + sha256(question);
    }

    private static String sha256(String input) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(md.digest(input.getBytes(StandardCharsets.UTF_8)));
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    public record GraphAnswer(String question, String content, long timestamp) {}
}
```

### 5-7. 배치 플러시 스케줄러

```java
package com.example.graphify.flush;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.redis.connection.stream.MapRecord;
import org.springframework.data.redis.connection.stream.Range;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.stream.Collectors;

@Slf4j
@Component
@RequiredArgsConstructor
public class GraphFlushScheduler {

    private final StringRedisTemplate redis;

    @Value("${graphify.raw-dir}")
    private String rawDir;

    @Value("${graphify.binary-path}")
    private String graphifyBin;

    @Value("${graphify.flush-min-events}")
    private int minEvents;

    private static final String STREAM_KEY = "events:inbound";

    @Scheduled(cron = "0 */15 * * * *")
    public void flushToGraphify() {
        List<MapRecord<String, Object, Object>> records =
            redis.opsForStream().range(STREAM_KEY, Range.unbounded());

        if (records == null || records.size() < minEvents) {
            log.debug("flush skip - events={}", records == null ? 0 : records.size());
            return;
        }

        try {
            writeBucket(records);
            runGraphifyUpdate();
            trimStream(records);
            bumpVersion();
            log.info("flush ok - events={}", records.size());
        } catch (Exception e) {
            log.error("flush failed", e);
        }
    }

    private void writeBucket(List<MapRecord<String, Object, Object>> records) throws IOException {
        String filename = LocalDateTime.now()
            .format(DateTimeFormatter.ofPattern("yyyyMMdd_HHmm")) + ".md";
        Path bucket = Paths.get(rawDir, "batch", filename);
        Files.createDirectories(bucket.getParent());

        String content = records.stream()
            .map(this::renderRecord)
            .collect(Collectors.joining("\n---\n\n"));

        Files.writeString(bucket, content);
    }

    private String renderRecord(MapRecord<String, Object, Object> record) {
        StringBuilder sb = new StringBuilder();
        sb.append("---\n");
        record.getValue().forEach((k, v) -> sb.append(k).append(": ").append(v).append("\n"));
        sb.append("---\n\n");
        Object text = record.getValue().get("text");
        if (text != null) sb.append(text);
        return sb.toString();
    }

    private void runGraphifyUpdate() throws IOException, InterruptedException {
        ProcessBuilder pb = new ProcessBuilder(graphifyBin, "update", rawDir);
        pb.redirectErrorStream(true);
        Process proc = pb.start();
        int exit = proc.waitFor();
        if (exit != 0) {
            throw new IOException("graphify update failed with exit code " + exit);
        }
    }

    private void trimStream(List<MapRecord<String, Object, Object>> records) {
        String lastId = records.get(records.size() - 1).getId().getValue();
        redis.opsForStream().trim(STREAM_KEY, 0L);
    }

    private void bumpVersion() {
        redis.opsForValue().increment("graphify:version");
    }
}
```

### 5-8. 스케줄러 활성화

메인 애플리케이션 클래스에 `@EnableScheduling` 추가:

```java
@SpringBootApplication
@EnableScheduling
public class GraphifyRagApplication {
    public static void main(String[] args) {
        SpringApplication.run(GraphifyRagApplication.class, args);
    }
}
```

---

## 6. M1 MacBook Pro PoC 환경 구성

### 6-1. 필요 소프트웨어

```bash
# Homebrew (이미 있다면 생략)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Redis 네이티브 설치 (Docker보다 가벼움)
brew install redis
brew services start redis

# Python 및 graphify
brew install pyenv
pyenv install 3.10.13
pyenv global 3.10.13
pip install graphifyy

# Ollama (로컬 LLM)
brew install ollama
brew services start ollama

# 추천 모델 (M1 Pro 16GB 기준)
ollama pull qwen2.5-coder:7b
ollama pull llama3.2:3b

# M1 Pro 32GB 이상이면
ollama pull qwen2.5-coder:14b
ollama pull llama3.1:8b

# M1 Max 32GB 이상
ollama pull qwen2.5-coder:32b

# JDK 21 ARM64
brew install openjdk@21
```

### 6-2. Redis 동작 확인

```bash
redis-cli ping
# PONG

redis-cli XADD events:inbound '*' source test text "hello"
redis-cli XLEN events:inbound
```

### 6-3. Ollama 모델 동작 확인

```bash
ollama run qwen2.5-coder:7b "Explain what an AST is in one sentence."
```

### 6-4. graphify 환경 변수

```bash
# ~/.zshrc 또는 ~/.bash_profile
export OPENAI_BASE_URL="http://localhost:11434/v1"
export OPENAI_API_KEY="ollama"
export GRAPHIFY_EXTRACT_MODEL="qwen2.5-coder:7b"
```

### 6-5. PoC 실행 순서

```bash
# 1. Spring Boot 애플리케이션 시작
cd graphify-rag
./gradlew bootRun

# 2. 테스트 이벤트 주입
curl -X POST http://localhost:8080/webhook/slack \
  -H "Content-Type: application/json" \
  -d '{"user":"minho","text":"인증 모듈이 Redis 세션을 어떻게 쓰는지 궁금합니다","channel":"dev"}'

# 3. Redis Streams 확인
redis-cli XLEN events:inbound

# 4. 15분 대기 또는 수동 flush 호출 (테스트용 엔드포인트 추가 권장)

# 5. 쿼리 테스트 (첫 호출: graphify 실행, 두 번째 호출: 캐시 HIT)
curl "http://localhost:8080/api/query?q=인증%20모듈%20동작%20방식"

# 6. Redis 캐시 확인
redis-cli KEYS "graphify:*"
```

### 6-6. PoC 성공 기준

| 지표 | 목표 |
|------|:----:|
| 이벤트 수집 지연 | < 100ms |
| 첫 쿼리 응답시간 | < 3초 |
| 캐시 HIT 응답시간 | < 50ms |
| 15분 배치 소요시간 | < 30초 |
| Redis 메모리 사용 | < 100MB |

---

## 7. 캐시 무효화 전략

### 7-1. 버전 키 기반 자동 무효화 (권장)

`INCR graphify:version`만으로 O(1) 무효화. 기존 캐시는 TTL 만료로 소멸.

```java
redis.opsForValue().increment("graphify:version");
```

### 7-2. 영역별 선택적 무효화

특정 커뮤니티만 업데이트된 경우:

```java
Set<String> keys = redis.keys("graphify:query:v" + oldVersion + ":*community_3*");
if (keys != null && !keys.isEmpty()) {
    redis.delete(keys);
}
```

**주의**: `KEYS` 명령은 프로덕션에서 블로킹이므로 `SCAN` 사용을 권장합니다.

### 7-3. 수동 전체 무효화 (운영 명령)

```bash
redis-cli --scan --pattern "graphify:query:*" | xargs redis-cli DEL
```

---

## 8. 운영 시 주의점

### 8-1. Redis 메모리 상한 설정

```
CONFIG SET maxmemory 2gb
CONFIG SET maxmemory-policy allkeys-lru
```

Streams는 별도로 `MAXLEN ~10000` 옵션 사용.

### 8-2. AOF 영속화 (중요 데이터인 경우)

```
CONFIG SET appendonly yes
CONFIG SET appendfsync everysec
```

### 8-3. Sentinel / Cluster

단일 Redis 장애가 치명적이라면 Sentinel 구성 또는 Redis Cluster 운영 고려.

### 8-4. 캐시 오염 방지

graphify 빌드 실패 시 자동 캐시 플러시 필요:

```java
try {
    runGraphifyUpdate();
    bumpVersion();
} catch (Exception e) {
    log.error("graphify failed, flushing cache", e);
    redis.opsForValue().increment("graphify:version");  // 오염 방지
    throw e;
}
```

### 8-5. 모니터링 지표

| 지표 | Redis 명령 |
|------|-----------|
| 캐시 HIT 비율 | `INFO stats` → `keyspace_hits / (hits + misses)` |
| 메모리 사용량 | `INFO memory` → `used_memory_human` |
| Streams 길이 | `XLEN events:inbound` |
| 현재 버전 | `GET graphify:version` |

Spring Boot Actuator + Micrometer 연동으로 Prometheus 수집 가능.

---

## 9. 도입 로드맵

| 주차 | 작업 | 산출물 | 검증 기준 |
|:----:|------|--------|----------|
| 1주 | 쿼리 캐시 도입 (`@Cacheable`) | 응답속도 개선 | 반복 질의 < 50ms |
| 2주 | Streams 버퍼 + 15분 배치 | 실시간 수집 | 이벤트 유실 0건 |
| 3주 | 버전 기반 무효화 | 일관성 보장 | 그래프 업데이트 후 stale 답변 0건 |
| 4주 | 모니터링 대시보드 | 운영 가시성 | HIT 비율 30%+ 달성 |

---

## 10. 코드 저장소 구조 제안

```
graphify-rag/
├── README.md
├── build.gradle
├── docker-compose.yml          Redis + Ollama 로컬 실행
├── src/main/java/com/example/graphify/
│   ├── GraphifyRagApplication.java
│   ├── config/
│   │   └── RedisConfig.java
│   ├── ingest/
│   │   ├── GraphEventCollector.java
│   │   └── GraphWebhookController.java
│   ├── query/
│   │   ├── GraphQueryService.java
│   │   └── GraphQueryController.java
│   └── flush/
│       └── GraphFlushScheduler.java
├── src/main/resources/
│   └── application.yml
└── docs/
    ├── graphify-as-graphrag.md
    └── redis-cache-integration.md    ← 이 문서
```

---

## 11. 다음 단계

1. **현재 장비 RAM 확인** — 권장 Ollama 모델 특정
2. **`docker-compose.yml` 작성** — Redis + Ollama 원클릭 기동 환경
3. **최소 동작 PoC 코드 작성** — 위 코드를 실행 가능한 프로젝트로 스캐폴딩
4. **샘플 코퍼스 선정** — 사내 공개 가능한 오픈소스 리포 1개
5. **벤치마크 측정** — 캐시 도입 전/후 응답시간 비교

위 다음 단계 중 어느 것부터 진행할지 요청해 주시면 이어서 작업하겠습니다.
