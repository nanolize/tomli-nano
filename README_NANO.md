# tomli-nano

[![nanolized by nanolize](https://img.shields.io/badge/nanolized_by-nanolize-76B900?style=flat&labelColor=050607)](https://nvlabs.github.io/nanolize/)
[![Upstream](https://img.shields.io/badge/upstream-hukkin%2Ftomli%4043a86ade-050607?style=flat&labelColor=16181B)](https://github.com/hukkin/tomli/tree/43a86ade8b795c6ef9b4ec53372a607cd1ed426f)
[![Rewritten Tokens](https://img.shields.io/badge/rewritten_tokens-%E2%88%9246.7%25-76B900?style=flat&labelColor=050607)](#2-size--scope-breakdown)
[![Behavior Checks](https://img.shields.io/badge/behavior_checks-17%2F17_pass-76B900?style=flat&labelColor=050607)](#3-verification--benchmarks)
[![License](https://img.shields.io/badge/license-MIT-4C7614?style=flat&labelColor=050607)](LICENSE)

A [*nanolize*](https://nvlabs.github.io/nanolize/) rewrite of [`hukkin/tomli`](https://github.com/hukkin/tomli/tree/43a86ade8b795c6ef9b4ec53372a607cd1ed426f) at commit `43a86ade` — **46.7% fewer rewritten tokens** (`13,185 → 7,026`, `−39.0%` code lines), keeping all **9 / 9 capabilities** and passing all **17 / 17 frozen behavior checks** (`237` test cases) and **3 / 3 installation checks**.

> The original upstream README is preserved in [`README.md`](README.md). To inspect the exact rewrite diff against the upstream snapshot, run `git diff cd717f8f 8e5a9f7a` (the upstream snapshot and the rewrite, the first two commits of this repository).

---

## 1. Nanolization Summary

| Field | Value |
|---|---|
| **Upstream Repository** | [`hukkin/tomli`](https://github.com/hukkin/tomli) |
| **Base Commit** | [`43a86ade8b795c6ef9b4ec53372a607cd1ed426f`](https://github.com/hukkin/tomli/tree/43a86ade8b795c6ef9b4ec53372a607cd1ed426f) (`43a86ade`) |
| **License** | MIT License ([`LICENSE`](LICENSE), [`LICENSE-HEADER`](LICENSE-HEADER)) |
| **Domain / Language** | Standards-compliant TOML parser · Python (`>=3.8`) |
| **Scope** | `all` — **9 / 9** capabilities retained (`8` verified, `1` internal `type-aliases` exempt/retired; `0` dropped) |
| **Rewritten Code Size (unified)** | `13,185 → 7,026` tokens (**−46.7%**, 53.29% retained; source `6,102`, config `924`) · `1,124 → 686` lines (**−39.0%**) · `8 → 8` rewritten files |
| **Job-Reported Size (incl. `benchmark/data.toml`)** | `14,690 → 8,531` tokens (**−41.9%**, 58.07% retained; includes `benchmark/data.toml`, `1,505` tokens on both sides) |
| **Kept Verbatim** | `LICENSE`, `README.md`, `pyproject.toml` (plus `src/tomli/__init__.py` unchanged) |
| **Behavior Checks** | **17 / 17 passed** (`237` test cases; `6` designed test files + `3` scenario files with `90` cases; `10` nanolize test files under `tests/`) |
| **Installation Checks** | **3 / 3 passed** (build, install, import) |
| **Performance Criteria** | Not measured (`performance=off`) |
| **Run Status** | `succeeded` (no gaps; see [Section 4](#4-verification-scope--known-gaps)) |
| **Run Cost & Wall Time** | `$34.70` · `30min` |
| **Harness & Agent** | *nanolize* (`main@e79de5dd`, v0.8.0) · Claude Fable 5.2 (`effort=high`, `scope=all`, `unattended=on`, `pair=on`, `parallel=on`, `untested=rewrite`) · `2026-12-02` |

---

## 2. Size & Scope Breakdown

Measured across source and configuration files (excluding tests; tiktoken `cl100k_base`):

| Category | Files (Orig → Nano) | Lines (Orig → Nano) | Tokens (Orig → Nano) | Token Change |
|---|---:|---:|---:|---:|
| **Rewritten source & config (unified)** (nano: `6,102` source, `924` config) | 8 → 8 (code) | 1,124 → 686 | 13,185 → 7,026 | **−46.7%** |
| **Job-reported** (incl. `benchmark/data.toml` `1,505` tokens on both sides) | — | — | 14,690 → 8,531 | **−41.9%** |
| **Kept verbatim** (`LICENSE`, `README.md`, `pyproject.toml`, `src/tomli/__init__.py`) | 4 → 4 | — | — | 0.0% |

---

## 3. Verification & Benchmarks

### 3.1 Run Verification Summary

| Verification Track | Result | Notes |
|---|---|---|
| **Frozen behavior checks** | **17 / 17 pass** | `237` test cases (`6` designed test files + `3` scenario files with `90` cases under `tests/nanolize_contracts/`, plus full upstream TOML compliance test suite) |
| **Installation checks** | **3 / 3 pass** | Package builds, installs, and imports `tomli` cleanly |
| **Performance criteria** | Not measured | `performance=off` for the 2026-12-02 benchmark batch |
| **Run cost & wall time** | `$34.70` · `30min` | End-to-end *nanolize* rewrite run (queueing not counted) |

---

## 4. Verification Scope & Known Gaps

*nanolize* reports verification outcomes and boundaries explicitly rather than claiming complete equivalence:

- **Run status**: `succeeded` (`0` recorded gaps).
- **Internal capability without direct check**: `type-aliases` (`1` internal capability) was rewritten and marked exempt/retired without a dedicated behavior check.
- **Fuzzer dependency boundary**: `fuzzer/fuzz.py` imports `atheris`, which could not be built on the Linux aarch64 host; `2` designed behavior test files verified `fuzzer` without running live `atheris` fuzzing.
- **Upstream baseline skip**: `1` upstream test requires Python 3.15+ and skips on both trees.
- **No performance checks**: Run executed with `performance=off`.
- **Advisory size target**: `53.29%` retained (`−46.7%`) vs 50% advisory target.

---

## 5. Quick Start

### Installation

Requires Python 3.8+.

```bash
git clone https://github.com/nanolize/tomli-nano.git
cd tomli-nano

python -m pip install -e .
```

### Basic Usage

```python
import tomli

doc = tomli.loads('[project]\nname = "tomli-nano"\nversion = "2.0"\n')
print(doc)
```

### Running Tests

```bash
# Run frozen nanolize contract tests
python -m pytest tests/nanolize_contracts

# Run full test suite (incl. TOML compliance data)
python -m unittest discover -s tests
```

---

## 6. Repository Layout & Differences from Upstream

### Layout

- `src/tomli/` — Core TOML parser (`__init__.py`, `_parser.py`, `_re.py`, `_types.py`, `py.typed`)
- `benchmark/`, `fuzzer/`, `profiler/`, `scripts/` — Auxiliary benchmark, fuzzing, profiling, and tooling scripts
- `tests/` — Upstream TOML compliance test suite (`~990` data/test files) plus `10` frozen contract & scenario test files (`tests/nanolize_contracts/`)
- `pyproject.toml`, `setup.py` — Packaging metadata

### Key Differences from Upstream (`43a86ade`)

- **Rewritten modules**: Core parser (`_parser.py`, `_re.py`, `_types.py`) and auxiliary scripts rewritten cleanly (`1,124 → 686` lines, `−39.0%`; `13,185 → 7,026` tokens, `−46.7%`) while maintaining full TOML 1.0/1.1 compliance.
- **Non-functional repo files trimmed**: `.github/`, `.pre-commit-config.yaml`, `.flake8`, `.bumpversion.cfg`, `CHANGELOG.md`, `MANIFEST.in`, `tomllib.md`, and `zizmor.yaml` were removed during nanolization.
- **Preserved documentation**: Upstream [`README.md`](README.md) is kept at the repository root with a top notice linking here, and [`LICENSE`](LICENSE) / [`LICENSE-HEADER`](LICENSE-HEADER) are preserved verbatim.
- **Inspecting exact changes**: Commit 1 (`cd717f8f`) is the unmodified upstream snapshot at `43a86ade`; Commit 2 (`8e5a9f7a`) applies the nanolized rewrite and documentation. Later commits change this document only.

---

## 7. About *nanolize*, License & Citation

[*nanolize*](https://nvlabs.github.io/nanolize/) rewrites a repository from scratch into a nano one — cutting code tokens while preserving selected behaviors under frozen verification.

- **Project Page**: [nvlabs.github.io/nanolize/](https://nvlabs.github.io/nanolize/)
- **Documentation**: [ggeeyyi.github.io/nanolize-docs/](https://ggeeyyi.github.io/nanolize-docs/)
- **Organization**: [github.com/nanolize](https://github.com/nanolize)

### License & Attribution

This repository is a derivative work of [Tomli](https://github.com/hukkin/tomli) and remains licensed under the **MIT License** (see [`LICENSE`](LICENSE)). All original copyrights belong to Taneli Hukkinen.

### Citation

```bibtex
@misc{tomli,
  title        = {Tomli: A lil' TOML parser},
  author       = {Taneli Hukkinen},
  howpublished = {\url{https://github.com/hukkin/tomli}},
  year         = {2021}
}

@techreport{nanolize2026,
  title  = {nanolize Code with Agents},
  author = {{nanolize Contributors}},
  year   = {2026}
}
```
