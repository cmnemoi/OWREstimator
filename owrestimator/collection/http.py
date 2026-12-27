import time
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

TIMEOUT_IN_SECONDS = 30


class ThrottledJsonClient:
    def __init__(self, base_url: str, seconds_between_requests: float) -> None:
        self._base_url = base_url
        self._seconds_between_requests = seconds_between_requests
        self._last_request_at = float("-inf")
        self._session = requests.Session()
        self._session.headers["User-Agent"] = "OWREstimator dataset collector"
        self._session.mount("https://", HTTPAdapter(max_retries=_retries()))

    def get(self, path: str, **params: Any) -> Any:
        self._wait_for_turn()
        response = self._session.get(
            f"{self._base_url}/{path}", params=params, timeout=TIMEOUT_IN_SECONDS
        )
        response.raise_for_status()
        return response.json()

    def _wait_for_turn(self) -> None:
        elapsed = time.monotonic() - self._last_request_at
        time.sleep(max(0.0, self._seconds_between_requests - elapsed))
        self._last_request_at = time.monotonic()


def _retries() -> Retry:
    return Retry(
        total=5, backoff_factor=2, status_forcelist=[420, 429, 500, 502, 503, 504]
    )
