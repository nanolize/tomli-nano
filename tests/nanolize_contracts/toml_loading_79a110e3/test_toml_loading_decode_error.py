# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2021 Taneli Hukkinen
# Licensed to PSF under a Contributor Agreement.

from __future__ import annotations

from typing import Any
import warnings

import tomli

DEPRECATION_MESSAGE = (
    "Free-form arguments for TOMLDecodeError are deprecated. "
    "Please set 'msg' (str), 'doc' (str) and 'pos' (int) arguments only."
)


def decode_error(doc: str) -> tomli.TOMLDecodeError:
    try:
        tomli.loads(doc)
    except tomli.TOMLDecodeError as exc:
        return exc
    raise AssertionError(f"TOMLDecodeError not raised for {doc!r}")


def test_error_is_a_value_error() -> None:
    assert issubclass(tomli.TOMLDecodeError, ValueError)
    exc = tomli.TOMLDecodeError("error parsing", "v=1", 0)
    assert isinstance(exc, ValueError)
    try:
        tomli.loads("]] this is invalid TOML [[")
    except ValueError as caught:
        assert isinstance(caught, tomli.TOMLDecodeError)
    else:
        raise AssertionError("ValueError not raised")


def test_error_built_from_msg_doc_pos() -> None:
    msg = "error parsing"
    doc = "v=1\n[table]\nv='val'"
    exc = tomli.TOMLDecodeError(msg, doc, 13)
    assert exc.args == ("error parsing (at line 3, column 2)",)
    assert str(exc) == "error parsing (at line 3, column 2)"
    assert exc.msg == msg
    assert exc.doc == doc
    assert exc.pos == 13
    assert exc.lineno == 3
    assert exc.colno == 2


def test_error_built_from_keywords() -> None:
    exc = tomli.TOMLDecodeError(msg="bad", doc="a\nbc", pos=3)
    assert str(exc) == "bad (at line 2, column 2)"
    assert (exc.msg, exc.doc, exc.pos) == ("bad", "a\nbc", 3)
    assert (exc.lineno, exc.colno) == (2, 2)


def test_error_line_and_column_for_each_position() -> None:
    cases = [
        # doc, pos, lineno, colno, where
        ("doc", 0, 1, 1, "line 1, column 1"),
        ("doc", 2, 1, 3, "line 1, column 3"),
        ("doc", 3, 1, 4, "end of document"),
        ("", 0, 1, 1, "end of document"),
        ("a\nb\n", 1, 1, 2, "line 1, column 2"),
        ("a\nb\n", 2, 2, 1, "line 2, column 1"),
        ("a\nb\n", 3, 2, 2, "line 2, column 2"),
        ("a\nb\n", 4, 3, 1, "end of document"),
        ("a\n\nb", 2, 2, 1, "line 2, column 1"),
        ("a\n\nb", 3, 3, 1, "line 3, column 1"),
        ("a\nb", 100, 2, 99, "end of document"),
    ]
    for doc, pos, lineno, colno, where in cases:
        exc = tomli.TOMLDecodeError("m", doc, pos)
        case = (doc, pos)
        assert exc.lineno == lineno, case
        assert exc.colno == colno, case
        assert str(exc) == f"m (at {where})", case
        assert exc.args == (f"m (at {where})",), case
        assert (exc.msg, exc.doc, exc.pos) == ("m", doc, pos), case


def test_error_with_an_empty_message() -> None:
    exc = tomli.TOMLDecodeError("", "x", 0)
    assert exc.msg == ""
    assert str(exc) == " (at line 1, column 1)"


def test_three_argument_form_does_not_warn() -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        exc = tomli.TOMLDecodeError("m", "doc", 1)
        by_keyword = tomli.TOMLDecodeError(msg="m", doc="doc", pos=1)
    assert caught == []
    assert str(exc) == "m (at line 1, column 2)"
    assert str(by_keyword) == "m (at line 1, column 2)"


def test_deprecated_argument_forms_warn_and_keep_args() -> None:
    forms: list[tuple[Any, ...]] = [
        (),
        ("err msg",),
        (None,),
        (None, "doc"),
        ("err msg", None),
        ("err msg", "doc"),
        (None, "doc", None),
        ("err msg", "doc", None),
        ("err msg", "doc", 1.0),
        (1, "doc", 2),
        ("err msg", b"doc", 2),
        ("one", "two", "three", "four"),
        ("one", "two", 3, "four", "five"),
    ]
    for args in forms:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            exc = tomli.TOMLDecodeError(*args)
        assert len(caught) == 1, args
        assert issubclass(caught[0].category, DeprecationWarning), args
        assert str(caught[0].message) == DEPRECATION_MESSAGE, args
        assert exc.args == args, args
        assert isinstance(exc, ValueError), args


def test_deprecated_keyword_forms_keep_given_arguments_in_order() -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        only_msg = tomli.TOMLDecodeError(msg="only")
        doc_and_pos = tomli.TOMLDecodeError(doc="d", pos=0)
        only_pos = tomli.TOMLDecodeError(pos=7)
    assert len(caught) == 3
    for warning in caught:
        assert issubclass(warning.category, DeprecationWarning)
    assert only_msg.args == ("only",)
    assert str(only_msg) == "only"
    assert doc_and_pos.args == ("d", 0)
    assert only_pos.args == (7,)


def test_parse_errors_carry_message_document_and_position() -> None:
    cases = [
        # doc, msg, pos, lineno, colno
        (".", "Invalid statement", 0, 1, 1),
        ("val=.", "Invalid value", 4, 1, 5),
        ("\n\nval=.", "Invalid value", 6, 3, 5),
        ("\n\n.", "Invalid statement", 2, 3, 1),
        ("a = 1\n  !", "Invalid statement", 8, 2, 3),
        ("= 1", "Invalid statement", 0, 1, 1),
        (
            "a = 1 b = 2",
            "Expected newline or end of document after a statement",
            6,
            1,
            7,
        ),
        ("[t] x", "Expected newline or end of document after a statement", 4, 1, 5),
        ("a.= 1", "Invalid initial character for a key part", 2, 1, 3),
        ("a..b = 1", "Invalid initial character for a key part", 2, 1, 3),
        ("'''a''' = 1", "Expected '=' after a key in a key/value pair", 2, 1, 3),
        ("a = 1\n[t]\nb = 2\n[t]", "Cannot declare ('t',) twice", 18, 4, 3),
    ]
    for doc, msg, pos, lineno, colno in cases:
        exc = decode_error(doc)
        assert exc.msg == msg, doc
        assert exc.doc == doc, doc
        assert exc.pos == pos, doc
        assert exc.lineno == lineno, doc
        assert exc.colno == colno, doc
        assert str(exc) == f"{msg} (at line {lineno}, column {colno})", doc
        assert exc.args == (str(exc),), doc


def test_parse_errors_at_the_end_of_the_document() -> None:
    cases = [
        # doc, msg, lineno, colno
        ("\n\nfwfw=", "Invalid value", 3, 6),
        ("a =", "Invalid value", 1, 4),
        ("a", "Expected '=' after a key in a key/value pair", 1, 2),
        ("\t\n\n  x", "Expected '=' after a key in a key/value pair", 3, 4),
        ("a = [\n", "Invalid value", 2, 1),
        ("a = {", "Invalid initial character for a key part", 1, 6),
    ]
    for doc, msg, lineno, colno in cases:
        exc = decode_error(doc)
        assert exc.msg == msg, doc
        assert exc.doc == doc, doc
        assert exc.pos == len(doc), doc
        assert (exc.lineno, exc.colno) == (lineno, colno), doc
        assert str(exc) == f"{msg} (at end of document)", doc


def test_parse_error_position_counts_crlf_as_one_character() -> None:
    exc = decode_error("a = 1\r\nb = .")
    assert exc.msg == "Invalid value"
    assert exc.doc == "a = 1\nb = ."
    assert (exc.pos, exc.lineno, exc.colno) == (10, 2, 5)
    assert str(exc) == "Invalid value (at line 2, column 5)"
