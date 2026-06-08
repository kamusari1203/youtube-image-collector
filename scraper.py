"""이미지 다운로드 — 직접 URL 또는 DuckDuckGo Image Search 폴백"""

import re
import time
import urllib.request
import urllib.parse
import urllib.error
import json
from pathlib import Path
from parser import ImageSpec

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Referer": "https://toolguyd.com/",
}

def _normalize_url(url: str) -> list[str]:
    """i0.wp.com CDN 프록시 URL을 직접 URL로도 시도"""
    urls = [url]
    # WordPress.com CDN: https://i0.wp.com/domain/path → https://domain/path
    m = re.match(r"https://i\d+\.wp\.com/(.+)", url)
    if m:
        direct = "https://" + m.group(1)
        urls = [direct, url]  # 직접 URL 먼저 시도
    return urls
TIMEOUT = 15


def download_all(specs: list[ImageSpec], dest_dir: str) -> dict[str, str]:
    """
    각 ImageSpec을 순서대로 다운로드.
    Returns {filename: "ok" | "fallback" | "failed"}
    """
    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    results: dict[str, str] = {}

    for spec in specs:
        out_path = dest / spec.filename
        if out_path.exists():
            print(f"  [skip]  {spec.filename} (이미 존재)")
            results[spec.filename] = "ok"
            continue

        if spec.url:
            success = any(_download_url(u, out_path) for u in _normalize_url(spec.url))
            if success:
                print(f"  [ok]    {spec.filename}")
                results[spec.filename] = "ok"
                time.sleep(0.3)
                continue
            print(f"  [fail]  {spec.filename} - URL failed, DuckDuckGo fallback...")

        # DuckDuckGo 폴백
        keyword = spec.keyword or _filename_to_keyword(spec.filename)
        fallback_url = _ddg_image_search(keyword)
        if fallback_url and _download_url(fallback_url, out_path):
            print(f"  [ddg]   {spec.filename} ← '{keyword}'")
            results[spec.filename] = "fallback"
        else:
            print(f"  [ERROR] {spec.filename} - failed")
            results[spec.filename] = "failed"

        time.sleep(0.5)

    return results


def _download_url(url: str, dest: Path) -> bool:
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = resp.read()
        if len(data) < 1000:
            return False
        dest.write_bytes(data)
        return True
    except Exception:
        return False


def _ddg_image_search(keyword: str) -> str | None:
    """DuckDuckGo Image Search — 첫 번째 결과 URL 반환"""
    try:
        encoded = urllib.parse.quote(keyword)
        # DDG Instant Answer API (이미지 아님, 하지만 관련 URL 포함)
        api_url = f"https://api.duckduckgo.com/?q={encoded}&format=json&no_html=1&skip_disambig=1"
        req = urllib.request.Request(api_url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        # Image 필드 직접 확인
        img = data.get("Image") or data.get("thumbnail") or ""
        if img and img.startswith("http"):
            return img

        # RelatedTopics에서 이미지 추출
        for topic in data.get("RelatedTopics", []):
            icon = topic.get("Icon", {}).get("URL", "")
            if icon and icon.startswith("http"):
                return icon

        return None
    except Exception:
        return None


def _filename_to_keyword(filename: str) -> str:
    name = filename.rsplit(".", 1)[0]
    name = re.sub(r"^\d+_", "", name)
    return name.replace("_", " ")
