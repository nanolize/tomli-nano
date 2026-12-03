# Run under cProfile by `tox -e profile`.
from pathlib import Path

import tomli

benchmark_toml = (
    (Path(__file__).parent.parent / "benchmark" / "data.toml").read_bytes().decode()
)

# Repeated so that parsing outweighs the imports in the profile.
for _ in range(1000):
    tomli.loads(benchmark_toml)
