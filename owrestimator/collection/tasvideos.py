from typing import Iterator

from owrestimator.collection.http import ThrottledJsonClient
from owrestimator.collection.tas_publication import TasPublication

PAGE_SIZE = 100

_client = ThrottledJsonClient(
    "https://tasvideos.org/api/v1", seconds_between_requests=2
)


def get_current_publications() -> Iterator[TasPublication]:
    page = 1
    while payloads := _client.get("publications", pageSize=PAGE_SIZE, currentPage=page):
        for payload in payloads:
            if payload["obsoletedById"] is None:
                yield TasPublication.from_payload(payload)
        page += 1
