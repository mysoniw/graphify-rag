#!/bin/bash
# 샘플 코퍼스 준비 스크립트
# 사용: bash ingest/prepare_corpus.sh

set -e

CORPUS_DIR="$(cd "$(dirname "$0")/.." && pwd)/demo-corpus"
mkdir -p "$CORPUS_DIR"

echo "=========================================="
echo " 샘플 코퍼스 준비"
echo "=========================================="
echo ""
echo "저장 위치: $CORPUS_DIR"
echo ""

# 오픈소스 리포 (작은 규모로 선택)
echo "▸ Spring PetClinic 샘플 다운로드"
if [ ! -d "$CORPUS_DIR/spring-petclinic" ]; then
    git clone --depth 1 https://github.com/spring-projects/spring-petclinic.git \
        "$CORPUS_DIR/spring-petclinic"
fi

echo "▸ 규모 확인"
CODE_COUNT=$(find "$CORPUS_DIR/spring-petclinic" -name "*.java" 2>/dev/null | wc -l | tr -d ' ')
DOC_COUNT=$(find "$CORPUS_DIR/spring-petclinic" -name "*.md" 2>/dev/null | wc -l | tr -d ' ')
echo "  Java 파일:    $CODE_COUNT 개"
echo "  마크다운 파일: $DOC_COUNT 개"
echo ""

echo "=========================================="
echo " 완료"
echo "=========================================="
echo ""
echo "다음 단계:"
echo "  bash ingest/create_duplicates.sh    # 중복 문서 데모용 샘플 추가"
echo "  cd $CORPUS_DIR/spring-petclinic && graphify ."
echo ""
