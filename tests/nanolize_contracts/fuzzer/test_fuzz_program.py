# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2021 Taneli Hukkinen
# Licensed to PSF under a Contributor Agreement.

"""Tests of the program fuzzer/fuzz.py, run the way a user runs it.

The program needs the third-party fuzzing engine ``atheris``. The tests put a
small module of that name first on ``sys.path``. Like the engine does when it
is given input files on the command line, it calls the registered callback
once with the bytes of every file, and it lets an error of the callback reach
the caller. ``tomli_w`` is the installed one, except where a test needs a
writer that answers wrongly: such a test puts a scripted module of that name
on the path as well.
"""

from __future__ import annotations

import math
from pathlib import Path
import runpy
import sys
from typing import Any, Sequence
import warnings

import pytest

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

# The whole message of the error a document that changed ends the program with.
NOT_EQUAL = r"^Dicts not equal after roundtrip$"


def swapped_names() -> list[str]:
    return [name for name in sys.modules if name.split(".")[0] in SWAPPED]


def run_fuzzer(
    tmp_path: Path,
    seen: dict[str, Any],
    inputs: Sequence[bytes],
    replies: Sequence[object] | None = None,
    options: Sequence[str] = (),
) -> None:
    """Run fuzzer/fuzz.py as a program on the given input files.

    ``seen`` is filled with what the stand-ins saw, also when the program
    ends with an error. With ``replies`` a scripted ``tomli_w`` answers the
    program's calls of ``dumps`` in turn: a string is returned, a pair of an
    error's name and its message is raised.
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
    seen["argv"] = list(argv)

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
                seen["setup_calls"] = list(getattr(engine, "setup_calls", []))
                seen["finished"] = list(getattr(engine, "finished", []))
                writer: Any = sys.modules.get("tomli_w")
                seen["dumps_calls"] = list(getattr(writer, "calls", []))
    finally:
        sys.argv = saved_argv
        sys.path.remove(str(stand_ins))
        for name in swapped_names():
            sys.modules.pop(name)
        sys.modules.update(saved_modules)


def codepoints(text: str) -> str:
    return "[" + ", ".join(f"'0x{ord(char):x}'" for char in text) + "]"


def test_documents_that_survive_the_real_round_trip_pass_silently(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    documents = [
        b"",
        ASCII,
        ASCII + b"a = 1\n",
        ASCII + b'title = "x"\nflag = true\npi = 3.5\nneg = -17\n',
        ASCII + b"when = 1979-05-27T07:32:00-08:00\nday = 1979-05-27\n",
        ASCII + b"at = 07:32:00\nlocal = 1979-05-27T07:32:00\n",
        ASCII + b'[owner]\nname = "Tom"\n[owner.pet]\nlegs = [4, 4]\n',
        ASCII + b'[[fruit]]\nname = "apple"\n[[fruit]]\nname = "pear"\n',
        ASCII + b'point = {x = 1, y = [2, {z = "deep"}]}\nempty = []\n',
        ASCII + b'"quoted key" = "tab\\there"\ninf = inf\nminus = -inf\n',
    ]
    seen: dict[str, Any] = {}
    run_fuzzer(tmp_path, seen, documents)
    assert seen["finished"] == [f"input-{n}" for n in range(len(documents))]
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


@pytest.mark.parametrize(
    "document",
    [
        b"a = nan\n",
        b"a = -nan\nb = +nan\n",
        b"a = [1.5, nan]\n",
        b"a = [[nan], [[nan, 2.0]]]\n",
        b"a = {b = nan}\n",
        b"[t]\nx = nan\n[t.u]\ny = [nan]\n",
        b"[[t]]\nx = [{y = nan}]\n[[t]]\nx = nan\n",
    ],
)
def test_nan_values_do_not_fail_the_real_round_trip(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], document: bytes
) -> None:
    # Two NaNs never compare equal, so the comparison of the two documents
    # only holds when the program makes NaNs equal at every depth.
    seen: dict[str, Any] = {}
    run_fuzzer(tmp_path, seen, [ASCII + document])
    assert seen["finished"] == ["input-0"]
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_parsed_document_is_handed_to_the_writer(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    documents = [
        "a = 1\n",
        'b = "x"\n[t]\nc = [1, 2]\n',
        "",
    ]
    seen: dict[str, Any] = {}
    run_fuzzer(
        tmp_path,
        seen,
        [ASCII + document.encode("ascii") for document in documents],
        replies=documents,
    )
    assert seen["dumps_calls"] == [
        {"a": 1},
        {"b": "x", "t": {"c": [1, 2]}},
        {},
    ]
    assert seen["finished"] == ["input-0", "input-1", "input-2"]
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_writer_receives_nan_as_a_float(tmp_path: Path) -> None:
    seen: dict[str, Any] = {}
    run_fuzzer(tmp_path, seen, [ASCII + b"a = nan\n"], replies=["a = nan\n"])
    assert len(seen["dumps_calls"]) == 1
    document = seen["dumps_calls"][0]
    assert list(document) == ["a"]
    assert isinstance(document["a"], float)
    assert math.isnan(document["a"])
    assert seen["finished"] == ["input-0"]


@pytest.mark.parametrize(
    "document",
    [
        b"a = \n",
        b"= 1\n",
        b"a = 1\na = 2\n",
        b"[t]\n[t]\n",
        b'a = "unterminated\n',
        b"a = 1 b = 2\n",
        b"\x00",
    ],
)
def test_input_that_is_not_toml_is_ignored(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], document: bytes
) -> None:
    seen: dict[str, Any] = {}
    run_fuzzer(tmp_path, seen, [ASCII + document], replies=[])
    assert seen["dumps_calls"] == []
    assert seen["finished"] == ["input-0"]
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_input_nested_beyond_the_parser_limit_is_ignored(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # tomli.loads answers this document with a RecursionError.
    too_deep = b"a = " + 402 * b"[" + 402 * b"]"
    seen: dict[str, Any] = {}
    run_fuzzer(tmp_path, seen, [ASCII + too_deep], replies=[])
    assert seen["dumps_calls"] == []
    assert seen["finished"] == ["input-0"]
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_document_changed_by_the_round_trip_is_reported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = "a = 1\n"
    seen: dict[str, Any] = {}
    with pytest.raises(Exception, match=NOT_EQUAL):
        run_fuzzer(tmp_path, seen, [ASCII + b"a = 1\n"], replies=["a = 2\n"])
    assert seen["dumps_calls"] == [{"a": 1}]
    assert seen["finished"] == []
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "Original dict:\n"
        "{'a': 1}\n"
        "Roundtripped dict:\n"
        "{'a': 2}\n"
        "Input was <class 'str'>:\n"
        f"{text}\n"
        "Codepoints:\n"
        "['0x61', '0x20', '0x3d', '0x20', '0x31', '0xa']\n"
    )


def test_report_of_a_changed_document_shows_nans_normalized(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = "a = nan\nb = [nan, {c = nan}]\n"
    seen: dict[str, Any] = {}
    with pytest.raises(Exception, match=NOT_EQUAL):
        run_fuzzer(
            tmp_path,
            seen,
            [ASCII + text.encode("ascii")],
            replies=[text + "d = 1\n"],
        )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "Original dict:\n"
        "{'a': 'nan', 'b': ['nan', {'c': 'nan'}]}\n"
        "Roundtripped dict:\n"
        "{'a': 'nan', 'b': ['nan', {'c': 'nan'}], 'd': 1}\n"
        "Input was <class 'str'>:\n"
        f"{text}\n"
        "Codepoints:\n"
        f"{codepoints(text)}\n"
    )


def test_nan_that_the_round_trip_loses_is_reported(tmp_path: Path) -> None:
    # Normalizing must not hide a NaN that came back as another value.
    seen: dict[str, Any] = {}
    with pytest.raises(Exception, match=NOT_EQUAL):
        run_fuzzer(tmp_path, seen, [ASCII + b"a = nan\n"], replies=["a = inf\n"])
    assert seen["finished"] == []


def test_inputs_are_checked_one_after_another_until_one_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    inputs = [
        ASCII + b"not toml\n",
        ASCII + b"a = 1\n",
        ASCII + b"a = [\n",
        ASCII + b"b = 2\n",
        ASCII + b"c = 3\n",
    ]
    seen: dict[str, Any] = {}
    with pytest.raises(Exception, match=NOT_EQUAL):
        run_fuzzer(tmp_path, seen, inputs, replies=["a = 1\n", "b = 3\n", "c = 3\n"])
    # Only the two documents that parse reach the writer, in their order.
    assert seen["dumps_calls"] == [{"a": 1}, {"b": 2}]
    assert seen["finished"] == ["input-0", "input-1", "input-2"]
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "Original dict:\n"
        "{'b': 2}\n"
        "Roundtripped dict:\n"
        "{'b': 3}\n"
        "Input was <class 'str'>:\n"
        "b = 2\n\n"
        "Codepoints:\n"
        "['0x62', '0x20', '0x3d', '0x20', '0x32', '0xa']\n"
    )


def test_recursion_error_of_the_writer_is_ignored(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    seen: dict[str, Any] = {}
    run_fuzzer(
        tmp_path,
        seen,
        [ASCII + b"a = 1\n", ASCII + b"b = 2\n"],
        replies=[("RecursionError", "too deep"), "b = 2\n"],
    )
    assert seen["dumps_calls"] == [{"a": 1}, {"b": 2}]
    assert seen["finished"] == ["input-0", "input-1"]
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_other_error_of_the_writer_is_reported_and_raised(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = "k = 'v'\t# x"
    seen: dict[str, Any] = {}
    with pytest.raises(ValueError) as exc_info:
        run_fuzzer(
            tmp_path,
            seen,
            [ASCII + text.encode("ascii")],
            replies=[("ValueError", "cannot write this")],
        )
    assert str(exc_info.value) == "cannot write this"
    assert seen["dumps_calls"] == [{"k": "v"}]
    assert seen["finished"] == []
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "Input was <class 'str'>:\n"
        f"{text}\n"
        "Codepoints:\n"
        "['0x6b', '0x20', '0x3d', '0x20', '0x27', '0x76', '0x27', '0x9', '0x23',"
        " '0x20', '0x78']\n"
    )


def test_command_line_is_passed_to_the_engine(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    seen: dict[str, Any] = {}
    run_fuzzer(
        tmp_path,
        seen,
        [ASCII + b"a = 1\n"],
        options=["-max_len=64", "-len_control=10000"],
    )
    assert seen["argv"][2:] == ["-max_len=64", "-len_control=10000"]
    assert seen["setup_calls"] == [seen["argv"]]
    assert seen["finished"] == ["input-0"]
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_run_without_inputs_sets_the_engine_up_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    seen: dict[str, Any] = {}
    run_fuzzer(tmp_path, seen, [], replies=[])
    assert seen["setup_calls"] == [[str(FUZZ_PY)]]
    assert seen["dumps_calls"] == []
    assert seen["finished"] == []
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""
