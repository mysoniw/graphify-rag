#!/usr/bin/env python3
"""
시나리오 C — 기술 자산 통합 관리

graph.json에서 기술 스택 관련 노드를 추출하여:
- 프로젝트별 사용 라이브러리
- 라이브러리별 사용 프로젝트
- 버전 분포

사용법:
    python queries/tech_stack_query.py [graph.json 경로]
    python queries/tech_stack_query.py [graph.json 경로] --library spring-boot
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


DEFAULT_GRAPH_PATH = Path(__file__).parent.parent / "demo-corpus" / "duplicate-demo" / "graphify-out" / "graph.json"


# 알려진 라이브러리 패턴
LIBRARY_PATTERNS = {
    "spring-boot": r"spring[- ]boot",
    "log4j": r"log4j",
    "oracle": r"oracle\s*\d*",
    "redis": r"redis",
    "vue": r"vue(?:\.js)?",
    "react": r"react",
    "mybatis": r"mybatis",
    "hibernate": r"hibernate",
    "jackson": r"jackson",
    "lombok": r"lombok",
    "pinia": r"pinia",
    "axios": r"axios",
    "docker": r"docker",
    "kubernetes": r"kubernetes|k8s",
    "gradle": r"gradle",
}

VERSION_PATTERN = re.compile(r"(\d+\.\d+(?:\.\d+)?)")


def load_graph(path: Path) -> dict:
    if not path.exists():
        print(f"[오류] graph.json 없음: {path}")
        raise SystemExit(1)
    return json.loads(path.read_text(encoding="utf-8"))


def extract_tech_mentions(graph: dict) -> list:
    """노드 라벨·source_file을 훑어 기술 언급 추출"""
    mentions = []
    for node in graph.get("nodes", []):
        label = node.get("label", "") or ""
        source = node.get("source_file", "") or ""
        combined = f"{label} {source}".lower()

        for lib_name, pattern in LIBRARY_PATTERNS.items():
            if re.search(pattern, combined, re.IGNORECASE):
                # 해당 노드 또는 소스에서 버전 추출 시도
                version_match = VERSION_PATTERN.search(label)
                version = version_match.group(1) if version_match else None

                mentions.append({
                    "library": lib_name,
                    "version": version,
                    "source_file": source,
                    "node_label": label,
                    "node_id": node.get("id"),
                })
    return mentions


def aggregate_by_library(mentions: list) -> dict:
    """라이브러리별 집계"""
    agg = defaultdict(lambda: {"files": set(), "versions": Counter(), "nodes": []})
    for m in mentions:
        agg[m["library"]]["files"].add(m["source_file"])
        if m["version"]:
            agg[m["library"]]["versions"][m["version"]] += 1
        agg[m["library"]]["nodes"].append(m["node_label"])
    return agg


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("graph_path", nargs="?", default=str(DEFAULT_GRAPH_PATH))
    parser.add_argument("--library", help="특정 라이브러리만 조회", default=None)
    args = parser.parse_args()

    graph = load_graph(Path(args.graph_path))

    print("=" * 60)
    print(" 시나리오 C — 기술 자산 통합 관리")
    print("=" * 60)
    print(f"대상 그래프: {args.graph_path}")
    print(f"노드 수:    {len(graph.get('nodes', []))}")
    print()

    mentions = extract_tech_mentions(graph)
    if not mentions:
        print("  알려진 라이브러리 패턴과 일치하는 노드가 없습니다.")
        print("  그래프가 코드·기술문서를 포함하는지 확인하십시오.")
        return

    agg = aggregate_by_library(mentions)

    if args.library:
        lib = args.library.lower()
        if lib not in agg:
            print(f"  '{lib}' 관련 언급이 없습니다.")
            print(f"  발견된 라이브러리: {', '.join(agg.keys())}")
            return
        entry = agg[lib]
        print(f"▸ {lib.upper()} 상세")
        print(f"  언급 파일 수: {len(entry['files'])}")
        print(f"  버전 분포:")
        for ver, cnt in entry["versions"].most_common():
            print(f"    {ver}: {cnt}회")
        print(f"  파일 목록 (상위 10):")
        for f in sorted(entry["files"])[:10]:
            print(f"    - {f}")
        return

    # 전체 요약
    print("▸ 발견된 기술 자산")
    print()
    print(f"  {'라이브러리':15s} {'파일 수':>8s}  {'버전 분포'}")
    print(f"  {'-'*15} {'-'*8}  {'-'*40}")
    for lib, entry in sorted(agg.items(), key=lambda x: -len(x[1]["files"])):
        file_count = len(entry["files"])
        versions = ", ".join(f"{v}({c})" for v, c in entry["versions"].most_common(3))
        print(f"  {lib:15s} {file_count:>8d}  {versions if versions else '-'}")
    print()

    print("=" * 60)
    print(" 활용 예시")
    print("=" * 60)
    print()
    print("  특정 라이브러리 상세:")
    print(f"    python {Path(__file__).name} --library spring-boot")
    print()
    print("  보안 패치 영향 조회 (CVE-2021-44228 예시):")
    print(f"    python {Path(__file__).name} --library log4j")
    print()


if __name__ == "__main__":
    main()
