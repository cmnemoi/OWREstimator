from streamlit.testing.v1 import AppTest


def test_player_predicts_the_best_time_of_a_subcategory() -> None:
    app = AppTest.from_file("../../owrestimator/app/main.py", default_timeout=60).run()

    app.text_input[0].set_value("Dead Cells").run()
    assert app.selectbox[0].value == "Dead Cells"
    assert "Any% Warpless - Unseeded" in app.selectbox[1].options

    app.selectbox[1].select("Any% Warpless - Unseeded").run()
    app.button[0].click().run()

    assert not app.exception
    assert [metric.label for metric in app.metric] == [
        "World record",
        "Best possible time",
    ]


def test_player_is_told_when_the_game_does_not_exist() -> None:
    app = AppTest.from_file("../../owrestimator/app/main.py", default_timeout=60).run()

    app.text_input[0].set_value("zzzzqqqq not a game").run()

    assert "not been found" in app.error[0].value
