#!/bin/bash
# 환경 점검 스크립트
# 사용: bash setup/check_env.sh

set -e

echo "=========================================="
echo " graphify PoC 환경 점검"
echo "=========================================="
echo ""

# 시스템 정보
echo "▸ 시스템 정보"
echo "  macOS 버전: $(sw_vers -productVersion)"
echo "  아키텍처:   $(uname -m)"

MEM_GB=$(sysctl hw.memsize | awk '{print int($2/1024/1024/1024)}')
echo "  메모리:     ${MEM_GB} GB"

FREE_GB=$(df -g / | tail -1 | awk '{print $4}')
echo "  여유 공간:  ${FREE_GB} GB"
echo ""

# 필수 도구 확인
echo "▸ 필수 도구 확인"

check_cmd() {
    local cmd=$1
    local name=$2
    if command -v "$cmd" &>/dev/null; then
        local ver=$($cmd --version 2>&1 | head -1)
        echo "  ✓ $name: $ver"
        return 0
    else
        echo "  ✗ $name: 미설치"
        return 1
    fi
}

MISSING=0
check_cmd brew Homebrew || MISSING=$((MISSING+1))
check_cmd git Git || MISSING=$((MISSING+1))
check_cmd python3 Python3 || true   # 선택적
check_cmd java Java || true          # 선택적
check_cmd redis-cli Redis || true    # 설치 대상
check_cmd ollama Ollama || true      # 설치 대상
check_cmd graphify graphify || true  # 설치 대상
echo ""

# 경고 판단
echo "▸ PoC 가능 여부 판정"
if [ "$MEM_GB" -lt 8 ]; then
    echo "  ⚠️  메모리 8GB 미만 - PoC 어려움. 외부 Claude API 사용 권장."
elif [ "$MEM_GB" -lt 16 ]; then
    echo "  ○  메모리 8~16GB - Llama 3.2 3B로 제한 PoC 가능"
elif [ "$MEM_GB" -lt 32 ]; then
    echo "  ◎  메모리 16~32GB - Qwen2.5-Coder 7B PoC 권장"
else
    echo "  ★  메모리 32GB+ - Qwen2.5-Coder 14B+ 본격 PoC 가능"
fi

if [ "$FREE_GB" -lt 30 ]; then
    echo "  ⚠️  여유 공간 30GB 미만 - LLM 모델 다운로드에 부족할 수 있음"
fi

if [ "$MISSING" -gt 0 ]; then
    echo "  ⚠️  필수 도구 ${MISSING}개 누락 - install_all.sh 실행 필요"
else
    echo "  ✓  기본 도구 완비 - install_all.sh 진행 가능"
fi
echo ""

echo "=========================================="
echo " 다음 단계: bash setup/install_all.sh"
echo "=========================================="
