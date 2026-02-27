"""Получение slugs товаров из sitemap."""

import re

import requests

from alkoteka.config import AlkotekaConfig

CONFIG = AlkotekaConfig()

HEADERS = {
    "accept": "*/*",
    "accept-language": "ru,en;q=0.9",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}


def fetch_slugs(
    limit: int | None = None,
    proxy: str | None = None,
    timeout: int = 30,
) -> list[str]:
    """Получить slugs товаров из sitemap."""
    proxies = {"http": proxy, "https": proxy} if proxy else None
    resp = requests.get(CONFIG.sitemap_url, headers=HEADERS, proxies=proxies, timeout=timeout)
    resp.raise_for_status()
    urls = re.compile(r"<loc>(https://[^<]+)</loc>").findall(resp.text)
    slugs = [u.rstrip("/").rsplit("/", 1)[-1] for u in urls]
    return slugs[:limit] if limit else slugs
