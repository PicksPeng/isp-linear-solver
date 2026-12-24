"""Keep new measurements separate from the paper's archived CSV files."""
from pathlib import Path

BENCH = Path(__file__).resolve().parent
RESULTS = BENCH.parent / ".tools" / "results"


def result_path(name, override=None):
    path = (override if override is not None else RESULTS / name).resolve()
    if path.is_relative_to((BENCH / "data").resolve()):
        raise SystemExit(f"Refusing to overwrite archived benchmark data in {path.parent}")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path
