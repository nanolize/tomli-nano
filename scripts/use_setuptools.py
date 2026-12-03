from pathlib import Path
import tomllib

import tomli_w


def use_setuptools() -> None:
    """Overwrites pyproject.toml in place, without a backup."""
    pyproject = Path(__file__).parent.parent / "pyproject.toml"
    data = tomllib.loads(pyproject.read_bytes().decode())
    data["build-system"] = {
        "requires": ["setuptools>=77.0.3", "mypy[mypyc]>=1.15"],
        "build-backend": "setuptools.build_meta",
    }
    pyproject.write_bytes(tomli_w.dumps(data).encode())


if __name__ == "__main__":
    use_setuptools()
