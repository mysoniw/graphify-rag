#!/usr/bin/env python3
"""
시나리오 B — 문서 버전 자동 관리

graph.json에서 문서 메타데이터(captured_at, version, status)를 분석하여:
- 같은 주제의 신구 버전 쌍 탐지
- deprecated 문서 식별
- AI 답변 시 제외해야 할 문서 목록 생성

사용법:
    python queries/version_filter.py [graph.json 경로]
"""

import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path


DEFAULT_GRAPH_PATH = Path(__file__).parent.parent / "demo-corpus" / "duplicate-demo" / "graphify-out" / "graph.json"


def load_graph(path: Path) -> dict:
    if not path.exists():
        print(f"[오류] graph.json 없음: {path}")
        sys.exit(1)
    return json.loads(path.read_text(encoding="utf-8"))


def extract_doc_metadata(graph: dict) -> dict:
    """문서별 메타데이터 수집 (파일 단위로 집계)"""
    docs = {}
    for node in graph.get("nodes", []):
        if node.get("file_type") != "document":
            continue
        source_file = node.get("source_file", "")
        if not source_file or source_file in docs:
            continue
        docs[source_file] = {
            "source_file": source_file,
            "captured_at": node.get("captured_at"),
            "author": node.get("author"),
            "source_url": node.get("source_url"),
        }
    return docs


def find_version_pairs(graph: dict) -> list:
    """같은 주제의 신구 버전 쌍 추정

    휴리스틱:
    - 파일명에서 공통 접두어가 있고 버전 표기(v1, v2, old 등)가 다른 경우
    - 공유 개념이 50% 이상이면서 captured_at 차이가 90일 이상
    """
    docs = extract_doc_metadata(graph)

    # 공유 개념 기반 관련 문서 쌍 먼저 찾기
    nodes = {n["id"]: n for n in graph.get("nodes", [])}
    edges = graph.get("links", []) or graph.get("edges", [])

    doc_concepts = defaultdict(set)
    for edge in edges:
        src_id = edge.get("source")
        tgt_id = edge.get("target")
        src = nodes.get(src_id)
        tgt = nodes.get(tgt_id)
        if not src or not tgt:
            continue
        if src.get("file_type") == "document":
            doc_concepts[src["source_file"]].add(tgt_id)
        if tgt.get("file_type") == "document":
            doc_concepts[tgt["source_file"]].add(src_id)

    version_pairs = []
    doc_list = list(doc_concepts.keys())
    for i, f1 in enumerate(doc_list):
        for f2 in doc_list[i+1:]:
            shared = doc_concepts[f1] & doc_concepts[f2]
            union = doc_concepts[f1] | doc_concepts[f2]
            if not union:
                continue
            jaccard = len(shared) / len(union)

            # 이름 유사성
            name_similar = False
            name1 = Path(f1).stem.lower()
            name2 = Path(f2).stem.lower()
            common = set(name1.replace("-", "_").split("_")) & set(name2.replace("-", "_").split("_"))
            if len(common) >= 2:
                name_similar = True

            # 날짜 차이
            date_diff_days = None
            d1 = docs[f1].get("captured_at")
            d2 = docs[f2].get("captured_at")
            if d1 and d2:
                try:
                    dt1 = datetime.fromisoformat(d1.replace("Z", "+00:00").split("T")[0])
                    dt2 = datetime.fromisoformat(d2.replace("Z", "+00:00").split("T")[0])
                    date_diff_days = abs((dt2 - dt1).days)
                except Exception:
                    pass

            # 버전 쌍 조건
            if jaccard >= 0.5 and (name_similar or (date_diff_days and date_diff_days >= 90)):
                older = f1 if (d1 or "") < (d2 or "") else f2
                newer = f2 if older == f1 else f1
                version_pairs.append({
                    "older": older,
                    "newer": newer,
                    "older_date": docs[older].get("captured_at"),
                    "newer_date": docs[newer].get("captured_at"),
                    "jaccard": jaccard,
                    "days_apart": date_diff_days,
                })

    return sorted(version_pairs, key=lambda x: x["jaccard"], reverse=True)


def find_deprecated_docs(graph: dict) -> list:
    """명시적으로 deprecated 상태인 문서 찾기"""
    deprecated = []
    seen_files = set()

    for node in graph.get("nodes", []):
        source_file = node.get("source_file", "")
        if not source_file or source_file in seen_files:
            continue
        seen_files.add(source_file)

        # frontmatter status 또는 파일명에 old/deprecated
        name_lower = Path(source_file).name.lower()
        is_old_name = any(tag in name_lower for tag in ["old", "deprecated", "v0", "legacy"])

        if is_old_name and node.get("file_type") == "document":
            deprecated.append({
                "source_file": source_file,
                "captured_at": node.get("captured_at"),
                "reason": "파일명 패턴",
            })

    return deprecated


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_GRAPH_PATH
    graph = load_graph(path)

    print("=" * 60)
    print(" 시나리오 B — 문서 버전 자동 관리")
    print("=" * 60)
    print(f"대상 그래프: {path}")
    print()

    # 1. 명시적 deprecated
    print("▸ 명시적 Deprecated 문서")
    print()
    deprecated = find_deprecated_docs(graph)
    if deprecated:
        for d in deprecated:
            print(f"  🚫 {Path(d['source_file']).name}")
            print(f"     작성일: {d.get('captured_at', 'unknown')}")
            print(f"     사유:   {d['reason']}")
    else:
        print("  발견되지 않음.")
    print()

    # 2. 버전 쌍
    print("▸ 신구 버전 쌍 추정")
    print()
    pairs = find_version_pairs(graph)
    if pairs:
        for pair in pairs[:10]:
            print(f"  📄 최신: {Path(pair['newer']).name}")
            print(f"     작성일:  {pair['newer_date']}")
            print(f"  📄 이전: {Path(pair['older']).name}")
            print(f"     작성일:  {pair['older_date']}")
            print(f"     Jaccard: {pair['jaccard']:.2f}")
            if pair['days_apart']:
                print(f"     간격:    {pair['days_apart']}일")
            print()
    else:
        print("  신구 버전 쌍이 발견되지 않음.")
    print()

    # 3. AI 제외 목록
    print("▸ AI 답변 시 제외 권장 문서")
    print()
    exclude_list = set()
    for d in deprecated:
        exclude_list.add(d["source_file"])
    for pair in pairs:
        exclude_list.add(pair["older"])

    if exclude_list:
        for f in sorted(exclude_list):
            print(f"  ✗ {f}")
    else:
        print("  제외 권장 문서 없음.")
    print()

    print("=" * 60)
    print(" 권장 조치")
    print("=" * 60)
    print()
    print("  1. 명시적 deprecated 문서는 즉시 제외 처리")
    print("  2. 신구 버전 쌍은 검토 후 supersedes 관계 수동 확정")
    print("  3. AI 질의 API에서 exclude 리스트 적용")
    print()


if __name__ == "__main__":
    main()
