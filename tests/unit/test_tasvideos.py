from owrestimator.collection.tasvideos import TasVideos


def payload(id: int, obsoleted_by: object = None) -> dict:
    return {
        "id": id,
        "title": "NES Contra by Tarzan in 10:00.000",
        "goal": "baseline",
        "systemCode": "NES",
        "obsoletedById": obsoleted_by,
        "frames": 36000,
        "systemFrameRate": 60,
        "authors": ["Tarzan"],
        "createTimestamp": "2004-04-19T21:00:00",
    }


class FakeClient:
    def __init__(self, pages: list[list[dict]]) -> None:
        self._pages = pages

    def get(self, path: str, pageSize: int, currentPage: int) -> list[dict]:
        return self._pages[currentPage - 1]


def test_current_publications_are_read_from_every_page() -> None:
    pages = [[payload(1), payload(2, obsoleted_by=3)], [payload(3)], []]

    publications = TasVideos(FakeClient(pages)).current_publications()

    assert [publication.id for publication in publications] == [1, 3]
