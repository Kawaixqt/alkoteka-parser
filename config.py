from dataclasses import dataclass


@dataclass(frozen=True)
class AlkotekaConfig:
    """Константы и настройки"""

    sitemap_url: str = "https://alkoteka.com/sitemaps/sitemap-product-1.xml"
    api_base: str = "https://alkoteka.com/web-api/v1/product"
    product_base: str = "https://web.alkoteka.com/product"
    city_uuid: str = "4a70f9e0-46ae-11e7-83ff-00155d026416"
    test_url: str = "https://alkoteka.com/"

    # Лимиты
    max_concurrent_per_proxy: int = 10
    max_concurrent_total: int = 150
    proxy_check_timeout: int = 10
    proxy_check_workers: int = 10

    # Retry
    retry_times: int = 5
    retry_after_delay: int = 60
