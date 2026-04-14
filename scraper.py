"""Scrapea decisionpoint.ai una sola vez y guarda el catálogo en data/solutions.json."""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://decisionpoint.ai"
SITEMAP_INDEX = f"{BASE_URL}/sitemap.xml"
SUB_SITEMAPS = ["page-sitemap.xml", "ot_portfolio-sitemap.xml"]
OUTPUT_PATH = Path(__file__).parent / "data" / "solutions.json"
MAX_CONTENT_CHARS = 3000
MIN_CONTENT_CHARS = 200
HEADERS = {"User-Agent": "DP-Agent-Scraper/1.0 (+local)"}
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def fetch_urls_from_sitemap(sitemap_url: str) -> list[str]:
    resp = requests.get(sitemap_url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    return [loc.text.strip() for loc in root.findall(".//sm:url/sm:loc", NS) if loc.text]


def collect_target_urls() -> list[str]:
    resp = requests.get(SITEMAP_INDEX, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    sub_sitemap_urls = [
        loc.text.strip()
        for loc in root.findall(".//sm:sitemap/sm:loc", NS)
        if loc.text and any(name in loc.text for name in SUB_SITEMAPS)
    ]

    urls: list[str] = []
    for sm in sub_sitemap_urls:
        try:
            urls.extend(fetch_urls_from_sitemap(sm))
        except Exception as e:
            print(f"  ! No se pudo leer {sm}: {e}", file=sys.stderr)
    # dedupe preservando orden
    seen = set()
    return [u for u in urls if not (u in seen or seen.add(u))]


def extract_page(url: str) -> dict | None:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
    except Exception as e:
        print(f"  ! Falló {url}: {e}", file=sys.stderr)
        return None

    soup = BeautifulSoup(resp.text, "lxml")

    for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "form"]):
        tag.decompose()

    title = ""
    if soup.h1 and soup.h1.get_text(strip=True):
        title = soup.h1.get_text(strip=True)
    elif soup.title:
        title = soup.title.get_text(strip=True)

    meta_desc_tag = soup.find("meta", attrs={"name": "description"})
    summary = meta_desc_tag["content"].strip() if meta_desc_tag and meta_desc_tag.get("content") else ""

    main = soup.find("main") or soup.find("article") or soup.body
    raw_text = main.get_text(separator=" ", strip=True) if main else ""
    content = re.sub(r"\s+", " ", raw_text).strip()

    if len(content) < MIN_CONTENT_CHARS:
        return None

    if len(content) > MAX_CONTENT_CHARS:
        content = content[:MAX_CONTENT_CHARS].rsplit(" ", 1)[0] + "…"

    return {"url": url, "title": title, "summary": summary, "content": content}


def main() -> None:
    print(f"Scrapeando {BASE_URL} …")
    urls = collect_target_urls()
    print(f"  {len(urls)} URLs candidatas en sitemaps.")

    pages: list[dict] = []
    for i, url in enumerate(urls, 1):
        print(f"  [{i}/{len(urls)}] {url}")
        page = extract_page(url)
        if page:
            pages.append(page)

    payload = {
        "company": "Decision Point",
        "source_url": BASE_URL,
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "pages": pages,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    size_kb = OUTPUT_PATH.stat().st_size / 1024
    print(f"\n✓ {len(pages)} páginas guardadas en {OUTPUT_PATH} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
