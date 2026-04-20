#!/bin/bash
# 전체 설치 자동화 스크립트
# 사용: bash setup/install_all.sh

set -e

echo "=========================================="
echo " graphify PoC 전체 설치"
echo "=========================================="
echo ""

# Homebrew 확인
if ! command -v brew &>/dev/null; then
    echo "▸ Homebrew 설치 중..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi

# Redis 설치
echo "▸ Redis 설치"
if ! command -v redis-cli &>/dev/null; then
    brew install redis
fi
brew services start redis || true
sleep 2
redis-cli ping
echo ""

# Python (pyenv)
echo "▸ Python 3.10 설치"
if ! command -v pyenv &>/dev/null; then
    brew install pyenv
    echo 'eval "$(pyenv init -)"' >> ~/.zshrc
fi

PYTHON_VERSION="3.10.13"
if ! pyenv versions | grep -q "$PYTHON_VERSION"; then
    pyenv install "$PYTHON_VERSION"
fi
pyenv global "$PYTHON_VERSION"
echo ""

# graphify
echo "▸ graphify 설치"
pip install --upgrade pip setuptools wheel
pip install graphifyy

# 오피스·영상 확장은 선택적
read -p "오피스 문서(docx/xlsx) 지원을 설치하시겠습니까? [y/N] " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    pip install 'graphifyy[office]'
fi

read -p "영상/음성(mp4/mp3) 지원을 설치하시겠습니까? [y/N] " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    pip install 'graphifyy[video]'
fi
echo ""

# Ollama
echo "▸ Ollama 설치"
if ! command -v ollama &>/dev/null; then
    brew install ollama
fi
brew services start ollama || true
sleep 3
echo ""

# LLM 모델 다운로드 (메모리 기준 자동 선택)
MEM_GB=$(sysctl hw.memsize | awk '{print int($2/1024/1024/1024)}')
echo "▸ LLM 모델 다운로드 (메모리 ${MEM_GB}GB 기준)"

if [ "$MEM_GB" -ge 32 ]; then
    echo "  Qwen2.5-Coder 14B + Llama 3.1 8B 다운로드"
    ollama pull qwen2.5-coder:14b
    ollama pull llama3.1:8b
elif [ "$MEM_GB" -ge 16 ]; then
    echo "  Qwen2.5-Coder 7B + Llama 3.2 3B 다운로드"
    ollama pull qwen2.5-coder:7b
    ollama pull llama3.2:3b
else
    echo "  Llama 3.2 3B만 다운로드 (메모리 제약)"
    ollama pull llama3.2:3b
fi
echo ""

# JDK 21 (선택)
read -p "JDK 21을 설치하시겠습니까? (Spring Boot 연동용) [y/N] " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    brew install openjdk@21
    echo 'export PATH="/opt/homebrew/opt/openjdk@21/bin:$PATH"' >> ~/.zshrc
    echo "  ※ 새 터미널을 열거나 'source ~/.zshrc' 실행 필요"
fi
echo ""

echo "=========================================="
echo " 설치 완료"
echo "=========================================="
echo ""
echo "다음 단계:"
echo "  bash setup/verify_install.sh"
echo ""
