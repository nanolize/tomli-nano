# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2021 Taneli Hukkinen
# Licensed to PSF under a Contributor Agreement.

from __future__ import annotations

from decimal import Decimal
import io
from pathlib import Path
from typing import Any

import tomli

BINARY_MODE_MESSAGE = (
    "File must be opened in binary mode, e.g. use `open('foo.toml', 'rb')`"
)


def test_load_reads_a_file_opened_in_binary_mode(tmp_path: Path) -> None:
    path = tmp_path / "conf.toml"
    path.write_bytes(b"one=1 \n two='two' \n arr=[]\n[t]\nk = true\n")
    with open(path, "rb") as bin_file:
        result = tomli.load(bin_file)
    assert isinstance(result, dict)
    assert result == {"one": 1, "two": "two", "arr": [], "t": {"k": True}}


def test_load_reads_an_in_memory_binary_stream() -> None:
    assert tomli.load(io.BytesIO(b"a = 1\n[t]\nb = 'x'\n")) == {
        "a": 1,
        "t": {"b": "x"},
    }


def test_load_of_an_empty_stream_gives_an_empty_dict() -> None:
    result = tomli.load(io.BytesIO(b""))
    assert isinstance(result, dict)
    assert result == {}


def test_load_decodes_utf8() -> None:
    data = "name = 'café 中'\n".encode("utf-8")
    assert tomli.load(io.BytesIO(data)) == {"name": "café 中"}


def test_load_accepts_crlf_line_endings() -> None:
    assert tomli.load(io.BytesIO(b"a = 1\r\nb = 2\r\n")) == {"a": 1, "b": 2}


def test_load_rejects_bytes_that_are_not_utf8() -> None:
    try:
        tomli.load(io.BytesIO(b"a = '\xff'"))
    except UnicodeDecodeError as exc:
        assert exc.start == 5
        assert exc.object == b"a = '\xff'"
    else:
        raise AssertionError("UnicodeDecodeError not raised")


def test_load_rejects_a_file_opened_in_text_mode(tmp_path: Path) -> None:
    path = tmp_path / "conf.toml"
    path.write_bytes(b"one=1")
    with open(path, "r", encoding="utf-8") as txt_file:
        text_stream: Any = txt_file
        try:
            tomli.load(text_stream)
        except TypeError as exc:
            assert str(exc) == BINARY_MODE_MESSAGE
        else:
            raise AssertionError("TypeError not raised")


def test_load_rejects_an_in_memory_text_stream() -> None:
    text_stream: Any = io.StringIO("one=1")
    try:
        tomli.load(text_stream)
    except TypeError as exc:
        assert str(exc) == BINARY_MODE_MESSAGE
    else:
        raise AssertionError("TypeError not raised")


def test_load_raises_decode_error_for_invalid_toml() -> None:
    try:
        tomli.load(io.BytesIO(b"a = 1\nb = .\n"))
    except tomli.TOMLDecodeError as exc:
        assert str(exc) == "Invalid value (at line 2, column 5)"
        assert exc.msg == "Invalid value"
        assert exc.doc == "a = 1\nb = .\n"
        assert (exc.pos, exc.lineno, exc.colno) == (10, 2, 5)
    else:
        raise AssertionError("TOMLDecodeError not raised")


def test_load_passes_parse_float_on() -> None:
    result = tomli.load(io.BytesIO(b"f = 0.982492\ni = 3\n"), parse_float=Decimal)
    assert result == {"f": Decimal("0.982492"), "i": 3}
    assert isinstance(result["f"], Decimal)
    assert isinstance(result["i"], int)


def test_load_takes_parse_float_by_keyword_only() -> None:
    extra: Any = float
    try:
        tomli.load(io.BytesIO(b"a = 1"), extra)
    except TypeError:
        pass
    else:
        raise AssertionError("TypeError not raised")
    assert tomli.load(io.BytesIO(b"a = 1"), parse_float=float) == {"a": 1}


def test_load_reads_from_the_current_position_to_the_end() -> None:
    stream = io.BytesIO(b"a = 1\nb = 2\n")
    assert tomli.load(stream) == {"a": 1, "b": 2}
    assert tomli.load(stream) == {}
    stream.seek(6)
    assert tomli.load(stream) == {"b": 2}
    stream.seek(0)
    assert tomli.load(stream) == {"a": 1, "b": 2}


def test_load_and_loads_agree(tmp_path: Path) -> None:
    text = "[[p]]\nn = 1\n[[p]]\nn = 2.5\nd = 1979-05-27\n"
    path = tmp_path / "doc.toml"
    path.write_bytes(text.encode("utf-8"))
    with open(path, "rb") as bin_file:
        loaded = tomli.load(bin_file)
    assert loaded == tomli.loads(text)
    assert loaded["p"][1]["n"] == 2.5
    assert len(loaded["p"]) == 2


def test_loads_rejects_arguments_that_are_not_str() -> None:
    cases: list[tuple[Any, str]] = [
        (b"v = 1", "bytes"),
        (bytearray(b"v = 1"), "bytearray"),
        (False, "bool"),
        (None, "NoneType"),
        (1, "int"),
        (["v = 1"], "list"),
    ]
    for bad, type_name in cases:
        try:
            tomli.loads(bad)
        except TypeError as exc:
            assert str(exc) == f"Expected str object, not '{type_name}'"
        else:
            raise AssertionError(f"TypeError not raised for {bad!r}")


def test_loads_takes_parse_float_by_keyword_only() -> None:
    extra: Any = float
    try:
        tomli.loads("a = 1.0", extra)
    except TypeError:
        pass
    else:
        raise AssertionError("TypeError not raised")
    assert tomli.loads("a = 1.0", parse_float=float) == {"a": 1.0}
