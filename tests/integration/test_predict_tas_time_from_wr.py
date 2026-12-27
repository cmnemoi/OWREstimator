import datetime

from owrestimator.app.ml import predict_tas_time_from_wr
from owrestimator.collection.collect import Game, WorldRecord


def test_predict_tas_time_from_wr() -> None:
    eight_years_ago = datetime.date.today().year - 8
    dead_cells = Game("dc", "Dead Cells", eight_years_ago, [])
    world_record = WorldRecord(105.967, 101, [], [], "https://run")

    assert predict_tas_time_from_wr(dead_cells, world_record) == 135.5705950429265
