"""
image_collector -- 대본 마크다운 기반 이미지 자동 수집
사용법: python main.py --script D:/youtube/2026-06-08/research_oscillating_tool.md
"""

import argparse
import sys
from datetime import date
from pathlib import Path

# Windows cp949 터미널에서 한글/특수문자 깨짐 방지
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from parser import parse_script
from scraper import download_all


def main():
    parser = argparse.ArgumentParser(description="대본 마크다운에서 이미지 수집")
    parser.add_argument("--script", required=True, help="마크다운 파일 경로")
    parser.add_argument(
        "--out",
        default=None,
        help="저장 폴더 (기본: 대본 파일 옆 images/)",
    )
    args = parser.parse_args()

    script_path = Path(args.script)
    if not script_path.exists():
        print(f"오류: 파일 없음 — {script_path}", file=sys.stderr)
        sys.exit(1)

    dest = Path(args.out) if args.out else script_path.parent / "images"

    print(f"[script] {script_path.name}")
    print(f"[dest]   {dest}\n")

    specs = parse_script(str(script_path))
    if not specs:
        print("파싱된 이미지 스펙 없음. 마크다운 형식을 확인하세요.")
        sys.exit(0)

    print(f"총 {len(specs)}개 이미지 수집 시작...\n")
    results = download_all(specs, str(dest))

    ok       = sum(1 for v in results.values() if v == "ok")
    fallback = sum(1 for v in results.values() if v == "fallback")
    failed   = sum(1 for v in results.values() if v == "failed")

    print(f"\n완료: 성공 {ok} / 폴백 {fallback} / 실패 {failed}")
    if failed:
        print("실패 목록:")
        for fn, status in results.items():
            if status == "failed":
                print(f"  - {fn}")


if __name__ == "__main__":
    main()
