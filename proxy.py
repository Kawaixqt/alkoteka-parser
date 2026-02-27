import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

from alkoteka.config import AlkotekaConfig

CONFIG = AlkotekaConfig()
HEADERS = {
    "accept": "*/*",
    "accept-language": "ru,en;q=0.9",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}


class ProxyManager:
    
    def __init__(self, urls: list[str] | None = None, config: AlkotekaConfig | None = None):
        self._config = config or CONFIG
        self._raw_urls = urls if urls is not None else self._load_from_env()
        self._verified: list[str] = []

    def _load_from_env(self) -> list[str]:
        return type(self).load_from_env()

    @staticmethod
    def load_from_env() -> list[str]:
        """Загружаем прокси из .env"""
        env = Path(__file__).parent.parent / ".env"
        if env.exists():
            load_dotenv(env, override=False)
        urls = []
        for p in (os.getenv("PROXIES") or "").split(","):
            p = p.strip()
            if p and p not in urls:
                urls.append(p if p.startswith("http") else f"http://{p}")
        return urls

    def verify(self, log: Any = None) -> list[str]:
        """Проверияем прокси, используем только рабочие"""
        if not self._raw_urls:
            self._verified = []
            return []

        def _check(url: str) -> bool:
            try:
                response = requests.get(
                    self._config.test_url,
                    headers=HEADERS,
                    proxies={"http": url, "https": url},
                    timeout=self._config.proxy_check_timeout,
                )
            except (requests.RequestException, OSError):
                return False
            else:
                return response.status_code == 200

        working = []

        with ThreadPoolExecutor(max_workers=self._config.proxy_check_workers) as ex:
            futures = {ex.submit(_check, u): u for u in self._raw_urls}
            for f in as_completed(futures):
                url = futures[f]
                host = (url.split("@")[-1] if "@" in url else url)[:60]
                try:
                    if f.result():
                        working.append(url)
                        self._log(log, "info", f"Прокси OK: {host}")
                    else:
                        self._log(log, "warning", f"Прокси недоступен: {host}")
                except (TimeoutError, OSError, ValueError) as e:
                    self._log(log, "warning", f"Прокси {host}: {e}")

        self._verified = working
        if working:
            self._log(log, "info", f"Рабочих прокси: {len(working)} из {len(self._raw_urls)}")
        return working

    def get(self, index: int) -> str | None:
        """Получаем прокси по индексу"""
        if not self._verified:
            return None
        return self._verified[index % len(self._verified)]

    def get_for_request(self, request_index: int) -> str | None:
        
        return self.get(request_index)

    @property
    def count(self) -> int:
        return len(self._verified)

    @property
    def verified_urls(self) -> list[str]:
        return self._verified.copy()

    def concurrent_requests(self) -> int:
        """Одновременные запросы."""
        if not self._verified:
            return 10
        return min(
            self._config.max_concurrent_per_proxy * len(self._verified),
            self._config.max_concurrent_total,
        )

    @staticmethod
    def _log(log: Any, level: str, msg: str) -> None:
        if log and hasattr(log, level):
            getattr(log, level)(msg)
