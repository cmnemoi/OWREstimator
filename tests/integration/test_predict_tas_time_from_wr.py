from owrestimator.app.ml import predict_tas_time_from_wr
from owrestimator.collection.collect import WorldRecord


def world_record(*run_times: float) -> WorldRecord:
    return WorldRecord(run_times[0], len(run_times), list(run_times), [], "https://run")


def test_deployed_model_predicts_a_time_faster_than_the_record() -> None:
    prediction = predict_tas_time_from_wr(world_record(100.0, 101.0, 130.0))

    assert 50 < prediction.time < 100
    assert 0 < prediction.fastest <= prediction.time <= prediction.slowest <= 100


def test_fought_record_is_closer_to_its_limit() -> None:
    fought = predict_tas_time_from_wr(world_record(100.0, 100.1, 100.2)).time
    unfought = predict_tas_time_from_wr(world_record(100.0, 180.0, 200.0)).time

    assert unfought < fought


def test_popular_leaderboard_has_a_smaller_typical_error() -> None:
    popular = predict_tas_time_from_wr(world_record(*range(100, 200)))
    obscure = predict_tas_time_from_wr(world_record(100.0, 101.0))

    assert popular.typical_error < obscure.typical_error
