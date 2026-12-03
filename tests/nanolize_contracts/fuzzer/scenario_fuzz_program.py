# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2021 Taneli Hukkinen
# Licensed to PSF under a Contributor Agreement.

"""Scenarios of the program fuzzer/fuzz.py, run the way a user runs it.

The program needs the third-party fuzzing engine ``atheris``. Each scenario
puts a small module of that name first on ``sys.path``. Like the engine does
when it is given input files on the command line, it calls the registered
callback once with the bytes of every file, and it lets an error of the
callback reach the caller. ``tomli_w`` is the installed one, except where a
scenario gives the answers of the writer: a scripted module of that name is
put on the path then.
"""

from __future__ import annotations

from pathlib import Path
import runpy
import sys
from typing import Any, Sequence
import warnings

FUZZ_PY = Path(__file__).resolve().parents[3] / "fuzzer" / "fuzz.py"

# The first byte of an input tells atheris' FuzzedDataProvider how to read the
# rest as text. This one stands for "one byte is one ASCII character".
ASCII = b"\x01"

ATHERIS_STAND_IN = '''
import contextlib
import os

setup_calls = []
finished = []
registered = []


@contextlib.contextmanager
def instrument_imports(include=None, exclude=None, enable_loader_override=True):
    yield


def instrument_func(func):
    return func


def instrument_all():
    pass


class FuzzedDataProvider:
    def __init__(self, input_bytes):
        self.data = bytes(input_bytes)

    def remaining_bytes(self):
        return len(self.data)

    def ConsumeUnicode(self, count):
        if count <= 0 or not self.data:
            return ""
        spec, rest = self.data[0], self.data[1:]
        if spec & 1:
            width = 1
        elif spec & 2:
            width = 2
        else:
            width = 4
        used = min(count, len(rest) // width) * width
        self.data = rest[used:]
        chars = []
        for start in range(0, used, width):
            code = int.from_bytes(rest[start : start + width], "little")
            if width == 1:
                code &= 0x7F
            elif width == 4:
                code &= 0x1FFFFF
                if code >= 0x110000:
                    code -= 0x110000
            chars.append(chr(code))
        return "".join(chars)

    def ConsumeUnicodeNoSurrogates(self, count):
        text = self.ConsumeUnicode(count)
        return "".join(
            chr(ord(c) - 0xD800) if 0xD800 <= ord(c) <= 0xDFFF else c for c in text
        )


def Setup(args, test_one_input, **kwargs):
    setup_calls.append(list(args))
    registered.append((list(args), test_one_input))
    return list(args)


def Fuzz():
    args, callback = registered[-1]
    for arg in args[1:]:
        if arg.startswith("-"):
            continue
        with open(arg, "rb") as input_file:
            data = input_file.read()
        callback(data)
        finished.append(os.path.basename(arg))
'''

TOMLI_W_STAND_IN = """
import copy

calls = []
replies = REPLIES


def dumps(obj, *args, **kwargs):
    calls.append(copy.deepcopy(obj))
    reply = replies[len(calls) - 1]
    if isinstance(reply, str):
        return reply
    kind, message = reply
    raise {"RecursionError": RecursionError, "ValueError": ValueError}[kind](message)
"""

SWAPPED = ("atheris", "tomli", "tomli_w")


def swapped_names() -> list[str]:
    return [name for name in sys.modules if name.split(".")[0] in SWAPPED]


def run_fuzzer(
    tmp_path: Path,
    inputs: Sequence[bytes],
    replies: Sequence[object] | None = None,
    options: Sequence[str] = (),
) -> dict[str, Any]:
    """Run fuzzer/fuzz.py as a program on the given input files.

    Returns what the stand-ins saw of a run that ended without an error: the
    inputs the callback returned from, what the scripted writer was called
    with, and the options the engine was set up with. With ``replies`` a
    scripted ``tomli_w`` answers the program's calls of ``dumps`` in turn: a
    string is returned, a pair of an error's name and its message is raised.
    """
    stand_ins = tmp_path / "stand_ins"
    stand_ins.mkdir()
    (stand_ins / "atheris.py").write_text(ATHERIS_STAND_IN, encoding="utf-8")
    if replies is not None:
        (stand_ins / "tomli_w.py").write_text(
            TOMLI_W_STAND_IN.replace("REPLIES", repr(list(replies))),
            encoding="utf-8",
        )
    input_dir = tmp_path / "inputs"
    input_dir.mkdir()
    input_paths = []
    for number, data in enumerate(inputs):
        input_path = input_dir / f"input-{number}"
        input_path.write_bytes(data)
        input_paths.append(str(input_path))
    argv = [str(FUZZ_PY), *input_paths, *options]
    seen: dict[str, Any] = {}

    # The program is written for a process of its own: give it fresh modules,
    # and put back afterwards what was loaded before.
    saved_modules = {name: sys.modules[name] for name in swapped_names()}
    for name in saved_modules:
        sys.modules.pop(name)
    saved_argv = sys.argv
    sys.path.insert(0, str(stand_ins))
    sys.argv = argv
    try:
        with warnings.catch_warnings():
            try:
                runpy.run_path(str(FUZZ_PY), run_name="__main__")
            finally:
                engine: Any = sys.modules.get("atheris")
                seen["finished"] = list(getattr(engine, "finished", []))
                seen["engine_options"] = [
                    [arg for arg in args if arg.startswith("-")]
                    for args in getattr(engine, "setup_calls", [])
                ]
                writer: Any = sys.modules.get("tomli_w")
                seen["writer_calls"] = [
                    repr(call) for call in getattr(writer, "calls", [])
                ]
    finally:
        sys.argv = saved_argv
        sys.path.remove(str(stand_ins))
        for name in swapped_names():
            sys.modules.pop(name)
        sys.modules.update(saved_modules)
    return seen


def scenario_writer_drops_a_key(tmp_path: Path) -> dict[str, Any]:
    return run_fuzzer(tmp_path, [ASCII + b"a = 1\nb = 2\n"], replies=["a = 1\n"])


def scenario_writer_adds_a_table(tmp_path: Path) -> dict[str, Any]:
    return run_fuzzer(tmp_path, [ASCII + b"a = 1\n"], replies=["a = 1\n[t]\n"])


def scenario_writer_returns_text_that_is_not_toml(tmp_path: Path) -> dict[str, Any]:
    return run_fuzzer(tmp_path, [ASCII + b"a = 1\n"], replies=["= broken"])


def scenario_writer_raises_value_error_on_empty_input(
    tmp_path: Path,
) -> dict[str, Any]:
    return run_fuzzer(tmp_path, [b""], replies=[("ValueError", "no document")])


def scenario_writer_raises_recursion_error_on_every_input(
    tmp_path: Path,
) -> dict[str, Any]:
    return run_fuzzer(
        tmp_path,
        [ASCII + b"a = 1\n", ASCII + b"b = [[2]]\n"],
        replies=[("RecursionError", "deep"), ("RecursionError", "deeper")],
    )


def scenario_writer_changes_a_datetime(tmp_path: Path) -> dict[str, Any]:
    return run_fuzzer(
        tmp_path,
        [ASCII + b"d = 1979-05-27T07:32:00Z\n"],
        replies=["d = 1979-05-27T07:32:01Z\n"],
    )


def scenario_writer_turns_nan_into_the_string_nan(tmp_path: Path) -> dict[str, Any]:
    return run_fuzzer(tmp_path, [ASCII + b"a = nan\n"], replies=['a = "nan"\n'])


def scenario_writer_turns_nan_into_zero(tmp_path: Path) -> dict[str, Any]:
    return run_fuzzer(tmp_path, [ASCII + b"a = [nan]\n"], replies=["a = [0.0]\n"])


def scenario_writer_reorders_keys(tmp_path: Path) -> dict[str, Any]:
    return run_fuzzer(tmp_path, [ASCII + b"a = 1\nb = 2\n"], replies=["b = 2\na = 1\n"])


def scenario_writer_reorders_an_array(tmp_path: Path) -> dict[str, Any]:
    return run_fuzzer(tmp_path, [ASCII + b"a = [1, 2]\n"], replies=["a = [2, 1]\n"])


def scenario_writer_turns_an_integer_into_a_float(tmp_path: Path) -> dict[str, Any]:
    return run_fuzzer(tmp_path, [ASCII + b"a = 1\n"], replies=["a = 1.0\n"])


def scenario_writer_turns_a_string_into_an_integer(tmp_path: Path) -> dict[str, Any]:
    return run_fuzzer(tmp_path, [ASCII + b'a = "1"\n'], replies=["a = 1\n"])


def scenario_second_of_two_inputs_changes_in_the_round_trip(
    tmp_path: Path,
) -> dict[str, Any]:
    return run_fuzzer(
        tmp_path,
        [ASCII + b"a = 1\n", ASCII + b"[t]\nx = 'y'\n"],
        replies=["a = 1\n", "[t]\nx = 'z'\n"],
    )


def scenario_input_with_control_characters_changes_in_the_round_trip(
    tmp_path: Path,
) -> dict[str, Any]:
    return run_fuzzer(
        tmp_path,
        [ASCII + b'a = "tab\\there"\t# c\r\n'],
        replies=['a = "tab there"\n'],
    )


def scenario_inline_tables_nested_beyond_the_parser_limit(
    tmp_path: Path,
) -> dict[str, Any]:
    return run_fuzzer(tmp_path, [ASCII + 402 * b"key = {" + 402 * b"}"], replies=[])


def scenario_inputs_that_are_not_toml(tmp_path: Path) -> dict[str, Any]:
    return run_fuzzer(
        tmp_path,
        [ASCII + b"a = 01\n", ASCII + b"[a\n", ASCII + b"a = 2021-02-30\n"],
        replies=[],
    )


def scenario_nan_in_arrays_and_tables_with_the_installed_writer(
    tmp_path: Path,
) -> dict[str, Any]:
    return run_fuzzer(
        tmp_path,
        [
            ASCII + b"a = [nan, [nan, {b = nan}]]\n",
            ASCII + b"[[t]]\nx = nan\n[[t]]\n[t.u]\ny = [-nan]\n",
        ],
    )


def scenario_typical_documents_with_the_installed_writer(
    tmp_path: Path,
) -> dict[str, Any]:
    return run_fuzzer(
        tmp_path,
        [
            ASCII + b'title = "x"\n[owner]\nborn = 1979-05-27T07:32:00-08:00\n',
            ASCII + b"ports = [8000, 8001]\nratio = 0.5\non = true\n",
            ASCII + b"# only a comment\n",
        ],
    )


def scenario_no_input_files_and_one_option(tmp_path: Path) -> dict[str, Any]:
    return run_fuzzer(tmp_path, [], replies=[], options=["-runs=0"])
