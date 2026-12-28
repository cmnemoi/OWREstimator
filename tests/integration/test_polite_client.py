import json
from collections.abc import Iterator
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread
from typing import Any

import pytest

from owrestimator.collection.polite_client import (
    CollectionRefused,
    NotFound,
    PoliteClient,
    ServiceUnavailable,
)

Response = tuple[int, dict[str, str], Any]
OK: Response = (200, {}, {"data": "ok"})


class FakeApi:
    def __init__(self) -> None:
        self.responses: list[Response] = []
        self.user_agents: list[str] = []
        self._server = HTTPServer(("127.0.0.1", 0), self._handler())
        self.url = f"http://127.0.0.1:{self._server.server_port}"
        Thread(target=self._server.serve_forever, args=(0.01,), daemon=True).start()

    @property
    def nb_of_requests(self) -> int:
        return len(self.user_agents)

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        api = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                api.user_agents.append(self.headers["User-Agent"])
                status, headers, body = api.responses.pop(0)
                self.send_response(status)
                for name, value in headers.items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(json.dumps(body).encode())

            def log_message(self, *_: Any) -> None:
                pass

        return Handler


class FakeTime:
    def __init__(self) -> None:
        self.now = 0.0
        self.waits: list[float] = []

    def sleep(self, seconds: float) -> None:
        self.waits.append(seconds)
        self.now += seconds


@pytest.fixture
def api() -> Iterator[FakeApi]:
    fake_api = FakeApi()
    yield fake_api
    fake_api.stop()


@pytest.fixture
def time() -> FakeTime:
    return FakeTime()


@pytest.fixture
def client(api: FakeApi, time: FakeTime, tmp_path: Path) -> PoliteClient:
    return PoliteClient(
        api.url,
        seconds_between_requests=10,
        user_agent="OWREstimator-scraper",
        cache_directory=tmp_path,
        sleep=time.sleep,
        clock=lambda: time.now,
    )


def test_client_identifies_itself(api: FakeApi, client: PoliteClient) -> None:
    api.responses = [OK]

    assert client.get("games") == {"data": "ok"}
    assert api.user_agents == ["OWREstimator-scraper"]


def test_requests_are_spaced(
    api: FakeApi, client: PoliteClient, time: FakeTime
) -> None:
    api.responses = [OK, OK]

    client.get("games", name="a")
    client.get("games", name="b")

    assert time.now == 10


def test_same_request_is_sent_only_once(api: FakeApi, client: PoliteClient) -> None:
    api.responses = [OK]

    assert client.get("games", name="a") == client.get("games", name="a")
    assert api.nb_of_requests == 1


@pytest.mark.parametrize("status", [420, 429, 500, 503])
def test_transient_failures_are_retried_no_faster_than_the_normal_pace(
    api: FakeApi, client: PoliteClient, time: FakeTime, status: int
) -> None:
    api.responses = [(status, {}, {}), (status, {}, {}), OK]

    assert client.get("games") == {"data": "ok"}
    assert time.now >= 20


def test_server_chooses_the_wait_with_retry_after(
    api: FakeApi, client: PoliteClient, time: FakeTime
) -> None:
    api.responses = [(429, {"Retry-After": "600"}, {}), OK]

    client.get("games")

    assert time.now >= 600


def test_retry_after_can_be_a_date(
    api: FakeApi, client: PoliteClient, time: FakeTime
) -> None:
    in_a_long_time = formatdate(4_000_000_000, usegmt=True)
    api.responses = [(503, {"Retry-After": in_a_long_time}, {})]

    with pytest.raises(ServiceUnavailable):
        client.get("games")

    assert api.nb_of_requests == 1


def test_client_gives_up_on_a_service_that_stays_unavailable(
    api: FakeApi, client: PoliteClient
) -> None:
    api.responses = [(503, {}, {})] * 10

    with pytest.raises(ServiceUnavailable):
        client.get("games")

    assert api.nb_of_requests == 5


@pytest.mark.parametrize("status", [401, 403])
def test_a_refusal_is_never_retried(
    api: FakeApi, client: PoliteClient, status: int
) -> None:
    api.responses = [(status, {}, {})]

    with pytest.raises(CollectionRefused):
        client.get("games")

    assert api.nb_of_requests == 1


@pytest.mark.parametrize("status", [400, 404])
def test_missing_resource_is_not_retried(
    api: FakeApi, client: PoliteClient, status: int
) -> None:
    api.responses = [(status, {}, {})]

    with pytest.raises(NotFound):
        client.get("games")

    assert api.nb_of_requests == 1


@pytest.mark.parametrize("status", [420, 429])
def test_client_slows_down_for_good_once_it_was_too_fast(
    api: FakeApi, client: PoliteClient, time: FakeTime, status: int
) -> None:
    api.responses = [(status, {}, {}), OK, OK]
    client.get("games", name="a")
    first_success_at = time.now

    client.get("games", name="b")

    assert time.now - first_success_at == 20


def test_client_keeps_its_pace_after_a_server_failure(
    api: FakeApi, client: PoliteClient, time: FakeTime
) -> None:
    api.responses = [(503, {}, {}), OK, OK]
    client.get("games", name="a")
    first_success_at = time.now

    client.get("games", name="b")

    assert time.now - first_success_at == 10


def test_impatient_client_fails_instead_of_making_its_user_wait(
    api: FakeApi, time: FakeTime, tmp_path: Path
) -> None:
    client = PoliteClient(
        api.url,
        seconds_between_requests=1,
        user_agent="OWREstimator",
        cache_directory=tmp_path,
        max_wait=5,
        sleep=time.sleep,
        clock=lambda: time.now,
    )
    api.responses = [(429, {"Retry-After": "600"}, {})]

    for _ in range(2):
        with pytest.raises(ServiceUnavailable):
            client.get("games")

    assert api.nb_of_requests == 1
    assert time.now == 0


def test_expired_cache_is_not_used(
    api: FakeApi, time: FakeTime, tmp_path: Path
) -> None:
    client = PoliteClient(
        api.url,
        seconds_between_requests=1,
        user_agent="OWREstimator",
        cache_directory=tmp_path,
        cache_lifetime=0,
        sleep=time.sleep,
        clock=lambda: time.now,
    )
    api.responses = [OK, OK]

    client.get("games")
    client.get("games")

    assert api.nb_of_requests == 2
