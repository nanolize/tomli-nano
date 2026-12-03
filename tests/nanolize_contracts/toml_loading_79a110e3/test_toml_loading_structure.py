# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2021 Taneli Hukkinen
# Licensed to PSF under a Contributor Agreement.

from __future__ import annotations

import tomli


def decode_error(doc: str) -> tomli.TOMLDecodeError:
    try:
        tomli.loads(doc)
    except tomli.TOMLDecodeError as exc:
        return exc
    raise AssertionError(f"TOMLDecodeError not raised for {doc!r}")


def test_public_names() -> None:
    assert sorted(tomli.__all__) == ["TOMLDecodeError", "load", "loads"]
    assert tomli.__version__ == "2.5.0"
    assert tomli.loads("v = 1") == {"v": 1}


def test_empty_documents() -> None:
    for doc in ("", "\n", "   \t", "# only a comment", "\r\n\r\n"):
        result = tomli.loads(doc)
        assert isinstance(result, dict), doc
        assert result == {}, doc


def test_key_value_pairs_at_the_root() -> None:
    result = tomli.loads("a = 1\n\n\n   \t\nb = 2   \t\n c\t=\t'three'\n")
    assert isinstance(result, dict)
    assert result == {"a": 1, "b": 2, "c": "three"}


def test_comments_and_crlf_line_endings() -> None:
    assert tomli.loads("a = 1 # c\r\nb = 2\r\n") == {"a": 1, "b": 2}
    doc = "#c\n[t] # c\nk = 1 # tab\tin comment\n# end"
    assert tomli.loads(doc) == {"t": {"k": 1}}


def test_bare_carriage_return_is_no_line_ending() -> None:
    exc = decode_error("a = 1\rb = 2")
    assert exc.msg == "Expected newline or end of document after a statement"
    assert (exc.pos, exc.lineno, exc.colno) == (5, 1, 6)


def test_control_character_in_comment_is_rejected() -> None:
    exc = decode_error("a = 1 # bad \x01 comment")
    assert exc.msg == "Found invalid character '\\x01'"
    assert (exc.pos, exc.lineno, exc.colno) == (12, 1, 13)


def test_key_kinds() -> None:
    doc = (
        "\"q.r\" = 4\n'lit key' = 5\n\"\" = 6\n1234 = 7\nbare-key_1 = 8\n"
        'true = 9\n"\\u00e9" = 10\nA = 11\na = 12'
    )
    assert tomli.loads(doc) == {
        "q.r": 4,
        "lit key": 5,
        "": 6,
        "1234": 7,
        "bare-key_1": 8,
        "true": 9,
        "\u00e9": 10,
        "A": 11,
        "a": 12,
    }


def test_dotted_keys_build_nested_tables() -> None:
    doc = "a.b.c = 1\na.b.d = 2\na.e = 3\n\"q.r\" . 's t' = 4\n3.14 = 9"
    result = tomli.loads(doc)
    assert result == {
        "a": {"b": {"c": 1, "d": 2}, "e": 3},
        "q.r": {"s t": 4},
        "3": {"14": 9},
    }
    assert isinstance(result["a"], dict)
    assert isinstance(result["a"]["b"], dict)


def test_tables() -> None:
    doc = "[t]\na = 1\n[t.sub]\nb = 2\n[other]\n"
    result = tomli.loads(doc)
    assert result == {"t": {"a": 1, "sub": {"b": 2}}, "other": {}}
    assert isinstance(result["t"], dict)
    assert isinstance(result["other"], dict)


def test_table_header_forms() -> None:
    doc = "[ a . b ]\nc . d = 1\n[ 'x y' . \"z\" ]\nk = 1"
    assert tomli.loads(doc) == {
        "a": {"b": {"c": {"d": 1}}},
        "x y": {"z": {"k": 1}},
    }


def test_super_table_may_follow_its_sub_table() -> None:
    doc = "[a.b.c]\nx = 1\n[a]\ny = 2"
    assert tomli.loads(doc) == {"a": {"b": {"c": {"x": 1}}, "y": 2}}


def test_dotted_keys_inside_a_table_section() -> None:
    doc = "[x]\ny.z = 1\n[x.w]\nv = 2"
    assert tomli.loads(doc) == {"x": {"y": {"z": 1}, "w": {"v": 2}}}


def test_table_declared_twice_is_rejected() -> None:
    exc = decode_error("[t]\n[t]")
    assert exc.msg == "Cannot declare ('t',) twice"
    assert (exc.pos, exc.lineno, exc.colno) == (6, 2, 3)
    assert str(exc) == "Cannot declare ('t',) twice (at line 2, column 3)"
    exc = decode_error("[a]\nb.c = 1\n[a.b]")
    assert exc.msg == "Cannot declare ('a', 'b') twice"


def test_key_defined_twice_is_rejected() -> None:
    for bad in ("a = 1\na = 2", "a.b = 1\na = 2", "a = 1\na.b = 2", "a = 1\n[a]"):
        exc = decode_error(bad)
        assert exc.msg == "Cannot overwrite a value", bad
        assert exc.lineno == 2, bad


def test_dotted_key_cannot_reopen_a_declared_table() -> None:
    exc = decode_error("[a.b]\n[a]\nb.c = 1")
    assert exc.msg == "Cannot redefine namespace ('a', 'b')"
    assert exc.lineno == 3


def test_arrays_of_tables() -> None:
    doc = (
        '[[players]]\nname = "Lehtinen"\nnumber = 26\n\n'
        '[[players]]\nname = "Numminen"\nnumber = 27\n'
    )
    result = tomli.loads(doc)
    assert result == {
        "players": [
            {"name": "Lehtinen", "number": 26},
            {"name": "Numminen", "number": 27},
        ]
    }
    assert isinstance(result["players"], list)
    assert isinstance(result["players"][0], dict)


def test_empty_array_of_tables_entries() -> None:
    assert tomli.loads("[[a]]\n[[a]]\n[[a]]") == {"a": [{}, {}, {}]}
    assert tomli.loads("[[ a . b ]]\n") == {"a": {"b": [{}]}}


def test_nested_arrays_of_tables_attach_to_the_last_entry() -> None:
    doc = (
        "[[p]]\nn = 1\n[[p]]\nn = 2\n[[p.sub]]\nk = 'a'\n"
        "[[p.sub]]\nk = 'b'\n[p.t]\nz = 1"
    )
    assert tomli.loads(doc) == {
        "p": [
            {"n": 1},
            {"n": 2, "sub": [{"k": "a"}, {"k": "b"}], "t": {"z": 1}},
        ]
    }


def test_sub_table_may_be_declared_again_in_a_new_array_entry() -> None:
    doc = "[[a]]\nb = 1\n[a.c]\nd = 1\n[[a]]\n[a.c]\nd = 2"
    assert tomli.loads(doc) == {"a": [{"b": 1, "c": {"d": 1}}, {"c": {"d": 2}}]}


def test_array_of_tables_conflicts_are_rejected() -> None:
    exc = decode_error("[[a]]\n[a]")
    assert exc.msg == "Cannot declare ('a',) twice"
    exc = decode_error("[a]\n[[a]]")
    assert exc.msg == "Cannot overwrite a value"
    exc = decode_error("a = [1]\n[[a]]")
    assert exc.msg == "Cannot mutate immutable namespace ('a',)"
    assert (exc.pos, exc.lineno, exc.colno) == (11, 2, 4)


def test_unclosed_headers_are_rejected() -> None:
    exc = decode_error("[t")
    assert exc.msg == "Expected ']' at the end of a table declaration"
    assert str(exc) == (
        "Expected ']' at the end of a table declaration (at end of document)"
    )
    exc = decode_error("[[t]")
    assert exc.msg == "Expected ']]' at the end of an array declaration"
    assert (exc.pos, exc.lineno, exc.colno) == (3, 1, 4)
    for bad, pos in (("[]", 1), ("[[]]", 2)):
        exc = decode_error(bad)
        assert exc.msg == "Invalid initial character for a key part", bad
        assert exc.pos == pos, bad


def test_arrays() -> None:
    doc = (
        "a = [1, 2, 3]\nb = []\nc = [ [1, 2], ['a', \"b\"] ]\n"
        "e = [1, 'two', 3.0, true, {x = 1}]\nf = [ ]\ng = [1, [2, [3, []]]]"
    )
    result = tomli.loads(doc)
    assert result == {
        "a": [1, 2, 3],
        "b": [],
        "c": [[1, 2], ["a", "b"]],
        "e": [1, "two", 3.0, True, {"x": 1}],
        "f": [],
        "g": [1, [2, [3, []]]],
    }
    assert isinstance(result["a"], list)
    assert isinstance(result["b"], list)
    assert isinstance(result["c"][0], list)


def test_multiline_arrays_with_comments_and_trailing_comma() -> None:
    assert tomli.loads("d = [\n  1, # one\n  2,\n]") == {"d": [1, 2]}
    doc = "x = [\n# c\n 1 # c\n , # c\n 2\n# c\n]"
    assert tomli.loads(doc) == {"x": [1, 2]}


def test_malformed_arrays_are_rejected() -> None:
    exc = decode_error("a = [1, 2")
    assert exc.msg == "Unclosed array"
    assert str(exc) == "Unclosed array (at end of document)"
    exc = decode_error("a = [1 2]")
    assert exc.msg == "Unclosed array"
    assert (exc.pos, exc.lineno, exc.colno) == (7, 1, 8)
    exc = decode_error("a=1\nb=2\n\nc=[\n1,\n2\n3]")
    assert str(exc) == "Unclosed array (at line 7, column 1)"
    for bad, pos in (("a = [,]", 5), ("a = [1,,2]", 7)):
        exc = decode_error(bad)
        assert exc.msg == "Invalid value", bad
        assert exc.pos == pos, bad


def test_inline_tables() -> None:
    doc = (
        "a = {}\nb = {x = 1, y = 'two'}\nc = {p.q = 1, p.r = 2}\n"
        "d = { n = { m = [1] } }\nf = { }\ng.h = {i.j = 1}"
    )
    result = tomli.loads(doc)
    assert result == {
        "a": {},
        "b": {"x": 1, "y": "two"},
        "c": {"p": {"q": 1, "r": 2}},
        "d": {"n": {"m": [1]}},
        "f": {},
        "g": {"h": {"i": {"j": 1}}},
    }
    assert isinstance(result["a"], dict)
    assert isinstance(result["d"]["n"], dict)


def test_multiline_inline_tables_with_comments_and_trailing_comma() -> None:
    assert tomli.loads("e = {\n  x = 1, # c\n  y = 2,\n}") == {"e": {"x": 1, "y": 2}}
    doc = "x = {\n# c\n a = 1 # c\n , # c\n b = 2\n# c\n}"
    assert tomli.loads(doc) == {"x": {"a": 1, "b": 2}}


def test_inline_tables_in_an_array() -> None:
    assert tomli.loads("x = [ { a = 1 }, { a = 2 } ]") == {"x": [{"a": 1}, {"a": 2}]}


def test_malformed_inline_tables_are_rejected() -> None:
    exc = decode_error("a = {x = 1")
    assert str(exc) == "Unclosed inline table (at end of document)"
    exc = decode_error("a = {x = 1 y = 2}")
    assert exc.msg == "Unclosed inline table"
    assert (exc.pos, exc.lineno, exc.colno) == (11, 1, 12)
    exc = decode_error("a = {x = 1, x = 2}")
    assert exc.msg == "Duplicate inline table key 'x'"
    assert (exc.pos, exc.lineno, exc.colno) == (17, 1, 18)
    exc = decode_error("a = {,}")
    assert exc.msg == "Invalid initial character for a key part"
    assert exc.pos == 5


def test_inline_tables_and_arrays_cannot_be_extended() -> None:
    exc = decode_error("a = {x = 1}\na.y = 2")
    assert exc.msg == "Cannot mutate immutable namespace ('a',)"
    assert exc.lineno == 2
    exc = decode_error("a = {x = 1}\n[a]")
    assert exc.msg == "Cannot declare ('a',) twice"
    exc = decode_error("a = {x = 1}\n[a.b]")
    assert exc.msg == "Cannot declare ('a', 'b') twice"
    exc = decode_error("a = [[]]\na.b = 1")
    assert exc.msg == "Cannot mutate immutable namespace ('a',)"


def test_each_call_returns_a_fresh_document() -> None:
    doc = "[t]\nitems = [1, 2]\n"
    first = tomli.loads(doc)
    first["t"]["items"].append(3)
    first["extra"] = True
    second = tomli.loads(doc)
    assert second == {"t": {"items": [1, 2]}}
    assert first == {"t": {"items": [1, 2, 3]}, "extra": True}


def test_parsing_recovers_after_a_rejected_document() -> None:
    exc = decode_error("[t]\na = 1\n[t]")
    assert exc.msg == "Cannot declare ('t',) twice"
    assert tomli.loads("[t]\nb = 2") == {"t": {"b": 2}}
    assert tomli.loads("a = 3") == {"a": 3}
