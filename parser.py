"""마크다운 대본 파싱 — 이미지 URL 및 섹션별 검색 키워드 추출"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class ImageSpec:
    filename: str
    url: Optional[str] = None
    keyword: Optional[str] = None
    section: str = ""


def parse_script(md_path: str) -> list[ImageSpec]:
    """
    지원 형식 1: 순번_파일명 / URL 쌍 (섹션 8 스타일)
        01_DCS356D1_kit.jpg
        https://example.com/image.jpg

    지원 형식 2: 📷 인라인 URL
        📷 이미지: https://example.com/img.jpg
        📷 Bosch 설명: https://...

    지원 형식 3: keyword: 태그 (URL 없을 때 DuckDuckGo 검색)
        keyword: DeWalt DCS356 oscillating tool
    """
    text = Path(md_path).read_text(encoding="utf-8")
    specs: list[ImageSpec] = []
    current_section = ""

    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()

        # 섹션 헤더 추적
        if line.startswith("#"):
            current_section = line.lstrip("#").strip()

        # 형식 1: 순번_파일명 + 다음 줄 URL
        m = re.match(r"^(\d{2}_[\w\-\.]+\.(?:jpg|jpeg|png|webp))$", line, re.IGNORECASE)
        if m:
            filename = m.group(1)
            url = None
            if i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                if next_line.startswith("http"):
                    url = next_line
                    i += 1
            specs.append(ImageSpec(filename=filename, url=url, section=current_section))
            i += 1
            continue

        # 형식 2: 📷 인라인 (URL 포함)
        m = re.match(r".*📷.*?(https?://\S+)", line)
        if m:
            url = m.group(1).rstrip(")")
            filename = _url_to_filename(url, len(specs))
            specs.append(ImageSpec(filename=filename, url=url, section=current_section))
            i += 1
            continue

        # 형식 3: keyword: 태그
        m = re.match(r"^\s*keyword:\s*(.+)$", line, re.IGNORECASE)
        if m:
            keyword = m.group(1).strip()
            filename = f"{len(specs):02d}_{re.sub(r'[^a-z0-9]+', '_', keyword.lower())[:40]}.jpg"
            specs.append(ImageSpec(filename=filename, keyword=keyword, section=current_section))

        i += 1

    # 중복 파일명 제거
    seen: dict[str, int] = {}
    for spec in specs:
        base, ext = spec.filename.rsplit(".", 1) if "." in spec.filename else (spec.filename, "jpg")
        key = spec.filename
        if key in seen:
            seen[key] += 1
            spec.filename = f"{base}_{seen[key]}.{ext}"
        else:
            seen[key] = 0

    return specs


def _url_to_filename(url: str, idx: int) -> str:
    path_part = url.split("?")[0].rstrip("/")
    name = path_part.split("/")[-1]
    if re.search(r"\.(jpg|jpeg|png|webp)$", name, re.IGNORECASE):
        return f"{idx:02d}_{name}"
    return f"{idx:02d}_image.jpg"
