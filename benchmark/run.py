from pathlib import Path
import timeit

import pytomlpp
import rtoml
import toml
import tomlkit

import tomli


def run(run_count: int) -> None:
    data = (Path(__file__).parent / "data.toml").read_bytes().decode()
    parsers = (
        ("rtoml", rtoml.loads),
        ("pytomlpp", pytomlpp.loads),
        ("tomli", tomli.loads),
        ("toml", toml.loads),
        ("tomlkit", tomlkit.parse),
    )
    print(f"Parsing data.toml {run_count} times:")
    print("-" * 54)
    print("    parser |  exec time | performance (more is better)")
    print("-----------+------------+-----------------------------")
    baseline = None
    for name, parse in parsers:
        placeholder = "Running..."
        print(f"{name:>10} | {placeholder}", end="", flush=True)
        seconds = min(timeit.repeat(lambda: parse(data), number=run_count, repeat=5))
        print("\b" * len(placeholder) + f"{seconds:8.3g} s", end="")
        if baseline is None:
            baseline = seconds
            print(" | baseline (100%)")
        else:
            print(f" | {baseline / seconds:.2%}")


if __name__ == "__main__":
    run(5000)
