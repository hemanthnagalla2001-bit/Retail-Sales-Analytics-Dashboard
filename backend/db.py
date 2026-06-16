"""Database access helpers for the Flask backend."""
import os

from scripts.config import DB_PATH
from scripts.data_access import load_all_tables


class DatabaseNotReadyError(RuntimeError):
    """Raised when the pipeline has not been run yet and the DB is missing."""


def get_tables() -> dict:
    if not os.path.exists(DB_PATH):
        raise DatabaseNotReadyError(
            "Database not found. Run the data pipeline first: "
            "generate_sample_data.py -> clean_transform_data.py -> "
            "validate_data.py -> load_to_database.py"
        )
    return load_all_tables()
