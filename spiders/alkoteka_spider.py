import scrapy
from alkoteka.config import AlkotekaConfig
from alkoteka.product_card import ProductParser, to_product_url
from alkoteka.proxy import ProxyManager
from alkoteka.sitemap import fetch_slugs

CONFIG = AlkotekaConfig()


class AlkotekaProductSpider(scrapy.Spider):
    
    name = "alkoteka_product"
    custom_settings = {
        "ROBOTSTXT_OBEY": False,
        "DOWNLOAD_DELAY": 0.1,
    }

    def __init__(self, limit: int | None = None, use_proxy: str = "true", **kwargs):
        super().__init__(**kwargs)
        self.limit = int(limit) if limit and str(limit).isdigit() else None
        self._product_parser = ProductParser()
        self._item_count = 0

        raw_urls = ProxyManager.load_from_env() if use_proxy not in ("false", "0") else []
        self.proxy_manager = ProxyManager(raw_urls)
        if raw_urls:
            self.proxy_manager.verify(log=self.logger)
            self.logger.info(f"Используем {self.proxy_manager.count} прокси")

    @classmethod
    def from_crawler(cls, crawler, *args, **kwargs):
        spider = super().from_crawler(crawler, *args, **kwargs)
        concurrent = spider.proxy_manager.concurrent_requests()
        crawler.settings.set("CONCURRENT_REQUESTS", concurrent)
        crawler.settings.set("CONCURRENT_REQUESTS_PER_DOMAIN", concurrent)
        spider.logger.info(f"CONCURRENT_REQUESTS: {concurrent}")
        return spider

    async def start(self):
        proxy = self.proxy_manager.get(0) if self.proxy_manager.count else None
        slugs = fetch_slugs(limit=self.limit, proxy=proxy)
        self.logger.info(f"Slugs: {len(slugs)}")

        for slug in slugs:
            yield scrapy.Request(
                f"{CONFIG.api_base}/{slug}?city_uuid={CONFIG.city_uuid}",
                callback=self.parse,
                meta={"slug": slug},
                errback=self.errback,
                cookies={"alkoteka_age_confirm": "true", "alkoteka_cookies": "true"},
                headers={"accept": "*/*", "referer": "https://alkoteka.com/"},
            )

    def parse(self, response):
        slug = response.meta["slug"]
        proxy = response.request.meta.get("proxy", "")
        proxy_short = (proxy.split("@")[-1] if "@" in proxy else proxy)[:50] if proxy else "без прокси"

        if self._item_count < 5 or (self._item_count + 1) % 50 == 0:
            self.logger.info(f"Запрос [{self._item_count + 1}] через прокси: {proxy_short}")

        if response.status != 200:
            self.logger.warning(f"HTTP {response.status}: {slug} (прокси: {proxy_short})")
            return

        try:
            data = response.json()
            if not data.get("success"):
                return

            r = data.get("results") or data
            cat_slug = (r.get("category") or {}).get("slug") or ""
            url = to_product_url(slug, cat_slug)
            product = self._product_parser.parse(data, slug, url)

            self._item_count += 1
            self.logger.info(f"[{self._item_count}] {product['title']}")
            yield product
        except (ValueError, KeyError, TypeError, AttributeError):
            self.logger.exception(f"{slug}")

    def errback(self, failure):
        self.logger.error(f"{failure.request.meta.get('slug')}: {failure.getErrorMessage()}")
