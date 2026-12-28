import os

import mlflow

LOCAL_STORE = "sqlite:///mlflow.db"


def use_local_store_by_default() -> None:
    if "MLFLOW_TRACKING_URI" not in os.environ:
        mlflow.set_tracking_uri(LOCAL_STORE)
