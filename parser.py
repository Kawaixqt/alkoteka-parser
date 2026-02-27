from alkoteka.config import AlkotekaConfig
from alkoteka.product_card import ProductParser
from alkoteka.proxy import ProxyManager
from alkoteka.sitemap import fetch_slugs

CONFIG = AlkotekaConfig()
API_BASE = CONFIG.api_base
CITY_UUID = CONFIG.city_uuid
PRODUCT_BASE = CONFIG.product_base


load_proxy_urls = ProxyManager.load_from_env


def verify_proxies(urls: list[str], log=None) -> list[str]:
    """Проверка прокси"""
    mgr = ProxyManager(urls)
    return mgr.verify(log=log)


def get_slugs(limit: int | None = None, proxy_urls: list[str] | None = None) -> list[str]:
    """Получение slugs товаров из sitemap"""
    proxy = proxy_urls[0] if proxy_urls else None
    return fetch_slugs(limit=limit, proxy=proxy)


def parse_product(raw: dict, slug: str, url: str) -> dict:
    """Карточка товара"""
    return ProductParser().parse(raw, slug, url)
