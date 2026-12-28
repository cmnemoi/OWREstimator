import importlib
import os
import sys
import time
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def restore_modules(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in [name for name in sys.modules if name.startswith("owrestimator")]:
        monkeypatch.setitem(sys.modules, name, sys.modules[name])


def test_modules_are_loaded_again_once_their_files_are_updated() -> None:
    hot_update = importlib.import_module("owrestimator.app.hot_update")
    collect = importlib.import_module("owrestimator.collection.collect")

    hot_update.forget_outdated_modules()
    assert importlib.import_module("owrestimator.collection.collect") is collect

    source = Path(collect.__file__ or "")
    modified_at = source.stat().st_mtime
    try:
        os.utime(source, (time.time() + 10, time.time() + 10))
        hot_update.forget_outdated_modules()
        reloaded = importlib.import_module("owrestimator.collection.collect")
    finally:
        os.utime(source, (modified_at, modified_at))

    assert reloaded is not collect
