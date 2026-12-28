from collections.abc import Iterator

from owrestimator.collection.polite_client import PoliteClient
from owrestimator.collection.tas_publication import TasPublication

BASE_URL = "https://tasvideos.org/api/v1"
# The Crawl-delay of https://tasvideos.org/robots.txt
SECONDS_BETWEEN_REQUESTS = 60
PAGE_SIZE = 100


class TasVideos:
    def __init__(self, client: PoliteClient) -> None:
        self._client = client

    def current_publications(self) -> Iterator[TasPublication]:
        page = 1
        while payloads := self._client.get(
            "publications", pageSize=PAGE_SIZE, currentPage=page
        ):
            for payload in payloads:
                if payload["obsoletedById"] is None:
                    yield TasPublication.from_payload(payload)
            page += 1
