import logging
from scrapy import Request, Spider
from scrapy.http import Response
from twisted.internet import reactor
from twisted.internet.task import deferLater

RETRY_CODES = {429, 500, 502, 503, 504, 408, 522, 524}
log = logging.getLogger(__name__)


class ProxyRotationMiddleware:
    """Назначаем прокси каждому запросу"""

    def __init__(self, crawler=None):
        self._crawler = crawler

    @classmethod
    def from_crawler(cls, crawler):
        return cls(crawler=crawler)

    def process_request(self, request: Request, spider: Spider | None = None) -> None:
        spider = spider or (self._crawler.spider if self._crawler else None)
        if not spider:
            return
        proxy_manager = getattr(spider, "proxy_manager", None)
        if not proxy_manager or proxy_manager.count == 0:
            return
        if "proxy" in request.meta:
            return
        idx = getattr(spider, "_proxy_request_idx", 0)
        spider._proxy_request_idx = idx + 1  # noqa: SLF001
        proxy = proxy_manager.get(idx)
        if proxy:
            request.meta["proxy"] = proxy


class RetryWithBackoffMiddleware:
   
    def __init__(self, retry_times: int = 5, retry_after: int = 60):
        self.retry_times = retry_times
        self.retry_after = retry_after

    @classmethod
    def from_crawler(cls, crawler):
        return cls(
            retry_times=crawler.settings.getint("RETRY_TIMES", 5),
            retry_after=crawler.settings.getint("RETRY_AFTER_DELAY", 60),
        )

    def process_response(
        self, request: Request, response: Response, _spider=None
    ) -> Request | Response:
        if response.status not in RETRY_CODES:
            return response

        retry_times = request.meta.get("retry_times", self.retry_times)
        retry_count = request.meta.get("retry_count", 0)

        if retry_count >= retry_times:
            log.error(f"Исчерпаны повторы для {request.url[:80]} (HTTP {response.status})")
            return response

        delay = self._get_delay(response, retry_count)
        new_request = request.replace(
            meta={**request.meta, "retry_count": retry_count + 1},
            dont_filter=True,
        )
        log.warning(
            f"Повтор {retry_count + 1}/{retry_times} для {request.url[:80]} (HTTP {response.status}), задержка {delay:.0f}с"
        )
        return deferLater(reactor, delay, lambda: new_request)

    def _get_delay(self, response: Response, retry_count: int) -> float:
        if response.status == 429:
            ra = response.headers.get("Retry-After")
            if ra is not None:
                try:
                    return float(ra.decode().strip())
                except (ValueError, AttributeError):
                    pass
            return float(self.retry_after)
        return min(2 ** (retry_count + 1), 120)
