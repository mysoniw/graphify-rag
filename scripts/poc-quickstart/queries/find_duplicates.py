#!/usr/bin/env python3
"""
시나리오 A — 중복 문서 자동 탐지

graphify가 생성한 graph.json을 읽어 의미 유사도가 높은 문서 쌍을 찾습니다.
semantically_similar_to 엣지 또는 동일 커뮤니티 내 높은 개념 겹침을 기준으로 합니다.

사용법:
    python queries/find_duplicates.py [graph.json 경로]

graph.json 경로를 생략하면 demo-corpus/duplicate-demo/graphify-out/graph.json을 사용합니다.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path


DEFAULT_GRAPH_PATH = Path(__file__).parent.parent / "demo-corpus" / "duplicate-demo" / "graphify-out" / "graph.json"


def load_graph(path: Path) -> dict:
    if not path.exists():
        print(f"[오류] graph.json 없음: {path}")
        print(f"       먼저 graphify를 실행하세요:")
        print(f"       cd {path.parent.parent} && graphify .")
        sys.exit(1)
    return json.loads(path.read_text(encoding="utf-8"))


def find_similar_edges(graph: dict, min_confidence: float = 0.6) -> list:
    """semantically_similar_to 엣지를 신뢰도 순으로 반환"""
    edges = graph.get("links", []) or graph.get("edges", [])
    similar = []
    for edge in edges:
        if edge.get("relation") == "semantically_similar_to":
            score = float(edge.get("confidence_score", 0))
            if score >= min_confidence:
                similar.append((
                    edge.get("source"),
                    edge.get("target"),
                    score,
                    edge.get("confidence", ""),
                ))
    return sorted(similar, key=lambda x: x[2], reverse=True)


def find_document_overlap(graph: dict, min_shared: int = 3) -> list:
    """각 문서가 가진 고유 개념 노드 집합을 비교해 공유 개념이 많은 쌍을 반환"""
    nodes = graph.get("nodes", [])
    edges = graph.get("links", []) or graph.get("edges", [])

    doc_to_concepts = defaultdict(set)

    for edge in edges:
        src = edge.get("source")
        tgt = edge.get("target")
        src_node = next((n for n in nodes if n.get("id") == src), None)
        tgt_node = next((n for n in nodes if n.get("id") == tgt), None)
        if not src_node or not tgt_node:
            continue

        src_file = src_node.get("source_file", "")
        tgt_file = tgt_node.get("source_file", "")

        if src_node.get("file_type") == "document":
            doc_to_concepts[src_file].add(tgt)
        if tgt_node.get("file_type") == "document":
            doc_to_concepts[tgt_file].add(src)

    pairs = []
    files = list(doc_to_concepts.keys())
    for i, f1 in enumerate(files):
        for f2 in files[i+1:]:
            shared = doc_to_concepts[f1] & doc_to_concepts[f2]
            if len(shared) >= min_shared:
                union = doc_to_concepts[f1] | doc_to_concepts[f2]
                jaccard = len(shared) / len(union) if union else 0
                pairs.append((f1, f2, len(shared), jaccard, list(shared)[:5]))

    return sorted(pairs, key=lambda x: x[3], reverse=True)


def print_node_label(graph: dict, node_id: str) -> str:
    for n in graph.get("nodes", []):
        if n.get("id") == node_id:
            return n.get("label", node_id)
    return node_id


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_GRAPH_PATH
    graph = load_graph(path)

    print("=" * 60)
    print(" 시나리오 A — 중복 문서 자동 탐지")
    print("=" * 60)
    print(f"대상 그래프: {path}")
    print(f"노드 수:   {len(graph.get('nodes', []))}")
    print(f"엣지 수:   {len(graph.get('links', []) or graph.get('edges', []))}")
    print()

    # 방법 1: semantically_similar_to 엣지
    print("▸ 방법 1 — 의미 유사도 엣지 기반")
    print()
    similar_edges = find_similar_edges(graph, min_confidence=0.6)
    if similar_edges:
        print(f"  {len(similar_edges)}개 유사 관계 발견:")
        for src, tgt, score, conf in similar_edges[:10]:
            src_label = print_node_label(graph, src)
            tgt_label = print_node_label(graph, tgt)
            print(f"    [{conf:10s}] {score:.2f} | {src_label} ↔ {tgt_label}")
    else:
        print("  의미 유사도 엣지가 생성되지 않음.")
        print("  (graphify --mode deep 옵션으로 재실행하면 더 많은 유사도 엣지 생성)")
    print()

    # 방법 2: 문서 간 공유 개념 기반
    print("▸ 방법 2 — 공유 개념 기반 (Jaccard 유사도)")
    print()
    overlap_pairs = find_document_overlap(graph, min_shared=3)
    if overlap_pairs:
        print(f"  중복 의심 문서 쌍 {len(overlap_pairs)}개:")
        for f1, f2, shared_count, jaccard, examples in overlap_pairs[:10]:
            print()
            print(f"  {Path(f1).name} ↔ {Path(f2).name}")
            print(f"    공유 개념:   {shared_count}개")
            print(f"    Jaccard:    {jaccard:.2f}")
            example_labels = [print_node_label(graph, n) for n in examples]
            print(f"    예시 개념:  {', '.join(example_labels)}")
    else:
        print("  공유 개념 기준 중복 의심 문서 쌍이 발견되지 않음.")
    print()

    print("=" * 60)
    print(" 해석 가이드")
    print("=" * 60)
    print()
    print("  Jaccard ≥ 0.7:  중복 가능성 매우 높음, 병합 검토 필요")
    print("  Jaccard 0.4~0.7: 유사 주제, 참조 관계 명시 권장")
    print("  Jaccard < 0.4:   관련 있으나 중복 아님")
    print()


if __name__ == "__main__":
    main()
