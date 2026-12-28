import os

# MLflow reads it when it is imported, which only happens in this package.
os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")
