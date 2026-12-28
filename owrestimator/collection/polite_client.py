import hashlib
import json
import logging
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Callable, Optional

import requests

MAX_ATTEMPTS = 5
FIRST_BACKOFF_IN_SECONDS = 5
MAX_BACKOFF_IN_SECONDS = 300
MAX_WAIT_IN_SECONDS = 3600
TIMEOUT_IN_SECONDS = 30
CACHE_LIFETIME_IN_SECONDS = 7 * 24 * 3600

REFUSED = frozenset({401, 403})
NOT_FOUND = frozenset({400, 404})
# speedrun.com documents 420 when its rate limit is exceeded.
TOO_FAST = frozenset({420, 429})
TRANSIENT = TOO_FAST | {500, 502, 503, 504}

logger = logging.getLogger(__name__)


class CollectionRefused(Exception):
    """The service does not want to be collected: stop everything."""


class NotFound(Exception):
    pass


class ServiceUnavailable(Exception):
    """The service is struggling: stop, and resume the collection later."""


class PoliteClient:
    """Read a JSON API one request at a time, without ever hurrying it."""

    def __init__(
        self,
        base_url: str,
        seconds_between_requests: float,
        user_agent: str,
        cache_directory: Path,
        cache_lifetime: float = CACHE_LIFETIME_IN_SECONDS,
        max_wait: float = MAX_WAIT_IN_SECONDS,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._base_url = base_url
        self._seconds_between_requests = seconds_between_requests
        self._cache_directory = cache_directory
        self._cache_lifetime = cache_lifetime
        self._max_wait = max_wait
        self._sleep = sleep
        self._clock = clock
        self._next_request_at = float("-inf")
        self._session = requests.Session()
        self._session.headers["User-Agent"] = user_agent

    def get(self, path: str, **params: Any) -> Any:
        request = requests.Request("GET", f"{self._base_url}/{path}", params=params)
        prepared_request = self._session.prepare_request(request)
        cache_file = self._cache_file(prepared_request.url or "")
        if self._is_fresh(cache_file):
            return json.loads(cache_file.read_text(encoding="utf-8"))

        payload = self._fetch(prepared_request.url or "")
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(payload), encoding="utf-8")
        return payload

    def _fetch(self, url: str) -> Any:
        for attempt in range(MAX_ATTEMPTS):
            response = self._send(url)
            if response is not None and response.status_code not in TRANSIENT:
                return _read(response)
            self._postpone_next_request(url, attempt, response)
        raise ServiceUnavailable(f"{url} failed {MAX_ATTEMPTS} times")

    def _send(self, url: str) -> Optional[requests.Response]:
        wait = max(0.0, self._next_request_at - self._clock())
        if wait > self._max_wait:
            raise ServiceUnavailable(f"{url} must wait {wait:.0f} s")
        self._sleep(wait)
        try:
            return self._session.get(url, timeout=TIMEOUT_IN_SECONDS)
        except (requests.ConnectionError, requests.Timeout) as error:
            logger.warning("%s: %s", url, error)
            return None
        finally:
            self._next_request_at = self._clock() + self._seconds_between_requests

    def _postpone_next_request(
        self, url: str, attempt: int, response: Optional[requests.Response]
    ) -> None:
        status = "no response" if response is None else response.status_code
        if status in TOO_FAST:
            self._seconds_between_requests *= 2
        wait = _retry_after(response) + _full_jitter_backoff(attempt)
        logger.warning(
            "%s: %s, retrying in %.0f s or more, then one request every %.1f s",
            url,
            status,
            wait,
            self._seconds_between_requests,
        )
        self._next_request_at = max(self._next_request_at, self._clock() + wait)

    def _is_fresh(self, cache_file: Path) -> bool:
        return (
            cache_file.exists()
            and time.time() - cache_file.stat().st_mtime < self._cache_lifetime
        )

    def _cache_file(self, url: str) -> Path:
        return (
            self._cache_directory / f"{hashlib.sha256(url.encode()).hexdigest()}.json"
        )


def _read(response: requests.Response) -> Any:
    if response.status_code in REFUSED:
        raise CollectionRefused(f"{response.url}: {response.status_code}")
    if response.status_code in NOT_FOUND:
        raise NotFound(response.url)
    response.raise_for_status()
    return response.json()


def _full_jitter_backoff(attempt: int) -> float:
    return random.uniform(
        0, min(MAX_BACKOFF_IN_SECONDS, FIRST_BACKOFF_IN_SECONDS * 2**attempt)
    )


def _retry_after(response: Optional[requests.Response]) -> float:
    """The header holds either a number of seconds or an HTTP date."""
    value = "" if response is None else response.headers.get("Retry-After", "")
    if value.isdigit():
        return float(value)
    try:
        date = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, (date - datetime.now(timezone.utc)).total_seconds())
