"""Scrapy settings для парсера Alkoteka."""

BOT_NAME = "alkoteka"
SPIDER_MODULES = ["alkoteka.spiders"]
NEWSPIDER_MODULE = "alkoteka.spiders"

ROBOTSTXT_OBEY = False
FEED_EXPORT_ENCODING = "utf-8"
CONCURRENT_REQUESTS = 10
DOWNLOAD_DELAY = 1
LOG_LEVEL = "INFO"
HTTPERROR_ALLOW_ALL = True

# Повторные попытки при 429, 5xx
RETRY_TIMES = 5
RETRY_HTTP_CODES = [429, 500, 502, 503, 504, 408, 522, 524]
RETRY_AFTER_DELAY = 60  # Задержка при 429 без Retry-After (сек)

DOWNLOADER_MIDDLEWARES = {
    "alkoteka.middlewares.ProxyRotationMiddleware": 510,
    "alkoteka.middlewares.RetryWithBackoffMiddleware": 520,
    "scrapy.downloadermiddlewares.retry.RetryMiddleware": 550,
}
