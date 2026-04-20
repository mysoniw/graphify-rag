#!/bin/bash
# 설치 검증 스크립트
# 사용: bash setup/verify_install.sh

set -e

echo "=========================================="
echo " 설치 검증"
echo "=========================================="
echo ""

PASS=0
FAIL=0

check() {
    local name=$1
    local cmd=$2
    if eval "$cmd" &>/dev/null; then
        echo "  ✓ $name"
        PASS=$((PASS+1))
    else
        echo "  ✗ $name"
        FAIL=$((FAIL+1))
    fi
}

echo "▸ 기본 도구"
check "Homebrew"        "command -v brew"
check "Git"             "command -v git"
check "Python 3.10+"    "python3 -c 'import sys; exit(0 if sys.version_info >= (3,10) else 1)'"
echo ""

echo "▸ Redis"
check "Redis 설치"       "command -v redis-cli"
check "Redis 실행 중"    "redis-cli ping | grep -q PONG"
echo ""

echo "▸ Python 패키지"
check "graphifyy"       "python3 -c 'import graphify'"
check "graphify CLI"    "command -v graphify"
echo ""

echo "▸ Ollama"
check "Ollama 설치"     "command -v ollama"
check "Ollama 실행 중"   "curl -sf http://localhost:11434/api/tags"
echo ""

echo "▸ LLM 모델 (최소 1개)"
if ollama list 2>/dev/null | tail -n +2 | grep -qE '.'; then
    echo "  ✓ LLM 모델 최소 1개 이상 설치됨"
    ollama list | tail -n +2 | awk '{print "    - " $1}'
    PASS=$((PASS+1))
else
    echo "  ✗ LLM 모델 없음 - 'ollama pull qwen2.5-coder:7b' 실행"
    FAIL=$((FAIL+1))
fi
echo ""

echo "=========================================="
echo " 결과: 통과 $PASS / 실패 $FAIL"
echo "=========================================="

if [ "$FAIL" -gt 0 ]; then
    echo ""
    echo "일부 검증 실패. install_all.sh 재실행 또는 개별 확인 필요."
    exit 1
else
    echo ""
    echo "모든 검증 통과. 다음 단계 진행 가능."
    echo "  bash ingest/prepare_corpus.sh"
fi
