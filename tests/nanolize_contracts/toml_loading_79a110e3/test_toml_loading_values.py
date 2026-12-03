# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2021 Taneli Hukkinen
# Licensed to PSF under a Contributor Agreement.

from __future__ import annotations

import datetime
import math

import tomli


def decode_error(doc: str) -> tomli.TOMLDecodeError:
    try:
        tomli.loads(doc)
    except tomli.TOMLDecodeError as exc:
        return exc
    raise AssertionError(f"TOMLDecodeError not raised for {doc!r}")


def test_basic_string_escapes() -> None:
    doc = 'a = "x\\ty\\n\\"q\\"\\\\ \\u00e9 \\U0001F600 \\x41 \\e \\b \\f \\r"'
    value = tomli.loads(doc)["a"]
    assert isinstance(value, str)
    assert value == 'x\ty\n"q"\\ \u00e9 \U0001f600 A \x1b \x08 \x0c \r'


def test_basic_string_keeps_hash_and_tab() -> None:
    assert tomli.loads('a = "a#b\tc" # comment') == {"a": "a#b\tc"}


def test_literal_string_keeps_backslashes() -> None:
    value = tomli.loads("a = 'C:\\Users\\n'")["a"]
    assert isinstance(value, str)
    assert value == "C:\\Users\\n"


def test_empty_strings_of_all_four_kinds() -> None:
    doc = "a = \"\"\nb = ''\nc = \"\"\"\"\"\"\nd = ''''''"
    assert tomli.loads(doc) == {"a": "", "b": "", "c": "", "d": ""}


def test_multiline_basic_string_trims_first_newline_only() -> None:
    assert tomli.loads('a = """\nfirst\nsecond"""') == {"a": "first\nsecond"}
    assert tomli.loads('a = """\n\n x"""') == {"a": "\n x"}


def test_multiline_basic_string_line_ending_backslash() -> None:
    doc = 'a = """one \\\n    two \\\n\n  three"""'
    assert tomli.loads(doc) == {"a": "one two three"}
    assert tomli.loads('a = """x\\   \n   y"""') == {"a": "xy"}
    assert tomli.loads('a = """\\\n"""') == {"a": ""}


def test_multiline_basic_string_quotes_inside_and_at_end() -> None:
    assert tomli.loads('a = """a""b\'\'\'c"""') == {"a": "a\"\"b'''c"}
    assert tomli.loads('a = """"q""""') == {"a": '"q"'}
    assert tomli.loads('a = """"q"""""') == {"a": '"q""'}


def test_multiline_literal_string_is_raw() -> None:
    assert tomli.loads("a = '''\nraw \\n\nline'''") == {"a": "raw \\n\nline"}
    assert tomli.loads("a = '''\n\n x'''") == {"a": "\n x"}
    assert tomli.loads("a = '''a''b\"\"\"c'''") == {"a": "a''b\"\"\"c"}


def test_multiline_literal_string_apostrophes_at_end() -> None:
    assert tomli.loads("a = ''''quoted''''") == {"a": "'quoted'"}
    assert tomli.loads("a = '''''two'''''") == {"a": "''two''"}


def test_crlf_inside_multiline_strings_becomes_lf() -> None:
    assert tomli.loads('a = """x\r\ny"""') == {"a": "x\ny"}
    assert tomli.loads("a = '''x\r\ny'''") == {"a": "x\ny"}


def test_unicode_escape_scalar_value_boundaries() -> None:
    doc = 'a = "\\uD7FF\\uE000\\U0010FFFF"'
    assert tomli.loads(doc) == {"a": "\ud7ff\ue000\U0010ffff"}
    for bad in ('a = "\\uD800"', 'a = "\\uDFFF"', 'a = "\\U00110000"'):
        exc = decode_error(bad)
        assert exc.msg == "Escaped character is not a Unicode scalar value", bad


def test_hex_escape_values() -> None:
    assert tomli.loads('a = "\\x00\\x7f\\xff"') == {"a": "\x00\x7f\xff"}
    for bad in ('a = "\\xZZ"', 'a = "\\u12"', 'a = "\\U0001F60"'):
        exc = decode_error(bad)
        assert exc.msg == "Invalid hex value", bad
        assert exc.pos == 7, bad


def test_unknown_escape_is_rejected() -> None:
    exc = decode_error('a = "\\q"')
    assert exc.msg == "Unescaped '\\' in a string"
    assert str(exc) == "Unescaped '\\' in a string (at line 1, column 8)"


def test_control_characters_in_strings_are_rejected() -> None:
    assert tomli.loads("a='\t'\nb=\"\t\"") == {"a": "\t", "b": "\t"}
    exc = decode_error('a = "\x1f"')
    assert exc.msg == "Illegal character '\\x1f'"
    assert exc.pos == 5
    exc = decode_error('a = """\x7f"""')
    assert exc.msg == "Illegal character '\\x7f'"
    exc = decode_error("a = '''\x00'''")
    assert exc.msg == "Found invalid character '\\x00'"
    exc = decode_error("v = '\n'")
    assert exc.msg == "Found invalid character '\\n'"
    assert (exc.pos, exc.lineno, exc.colno) == (5, 1, 6)


def test_unterminated_strings_are_rejected() -> None:
    for bad, msg in (
        ('a = "abc', "Unterminated string"),
        ('a = """abc', "Unterminated string"),
        ("a = 'abc", "Expected \"'\""),
        ("a = '''abc", "Expected \"'''\""),
    ):
        exc = decode_error(bad)
        assert exc.msg == msg, bad
        assert exc.pos == len(bad), bad
        assert str(exc) == msg + " (at end of document)", bad


def test_decimal_integers() -> None:
    doc = "a = +1\nb = -17\nc = 0\nd = 1_000\nh = -0\ni = +0"
    result = tomli.loads(doc)
    assert result == {"a": 1, "b": -17, "c": 0, "d": 1000, "h": 0, "i": 0}
    for value in result.values():
        assert isinstance(value, int)
        assert not isinstance(value, bool)


def test_hex_octal_and_binary_integers() -> None:
    doc = "e = 0xDEAD_beef\nf = 0o755\ng = 0b1101\nh = 0x0"
    result = tomli.loads(doc)
    assert result == {"e": 3735928559, "f": 493, "g": 13, "h": 0}
    for value in result.values():
        assert isinstance(value, int)


def test_integers_beyond_64_bits() -> None:
    doc = "a = 9223372036854775808\nb = -9223372036854775809"
    assert tomli.loads(doc) == {
        "a": 9223372036854775808,
        "b": -9223372036854775809,
    }


def test_malformed_integers_are_rejected() -> None:
    for bad in ("a = 01", "a = 1__0", "a = 0x", "a = +0x1", "a = 0X1", "a = _1"):
        exc = decode_error(bad)
        assert exc.doc == bad
        assert exc.lineno == 1, bad


def test_floats() -> None:
    doc = (
        "a = 1.5\nb = -0.01\nc = 5e+22\nd = 1e06\ne = -2E-2\n"
        "f = 6.626e-34\ng = 9_224.1_0\nl = 1e1\nm = 0e0\nn = +1.0"
    )
    result = tomli.loads(doc)
    assert result == {
        "a": 1.5,
        "b": -0.01,
        "c": 5e22,
        "d": 1000000.0,
        "e": -0.02,
        "f": 6.626e-34,
        "g": 9224.1,
        "l": 10.0,
        "m": 0.0,
        "n": 1.0,
    }
    for key, value in result.items():
        assert isinstance(value, float), key


def test_negative_zero_float_keeps_its_sign() -> None:
    value = tomli.loads("k = -0.0")["k"]
    assert isinstance(value, float)
    assert value == 0.0
    assert math.copysign(1.0, value) == -1.0


def test_infinity_and_nan() -> None:
    result = tomli.loads("h = inf\ni = -inf\nj = +inf\nx = nan\ny = +nan\nz = -nan")
    assert sorted(result) == ["h", "i", "j", "x", "y", "z"]
    assert result["h"] == math.inf
    assert result["i"] == -math.inf
    assert result["j"] == math.inf
    for key in ("x", "y", "z"):
        assert isinstance(result[key], float), key
        assert math.isnan(result[key]), key


def test_malformed_floats_are_rejected() -> None:
    for bad in ("a = 1.", "a = .5", "a = 1e", "a = 1.e5", "a = 1_.0", "a = Inf"):
        exc = decode_error(bad)
        assert exc.doc == bad
        assert exc.lineno == 1, bad


def test_booleans() -> None:
    result = tomli.loads("a = true\nb = false")
    assert result == {"a": True, "b": False}
    assert isinstance(result["a"], bool)
    assert isinstance(result["b"], bool)


def test_booleans_are_lowercase_only() -> None:
    for bad in ("a = True", "a = FALSE", "a = tru"):
        exc = decode_error(bad)
        assert exc.msg == "Invalid value", bad
        assert exc.pos == 4, bad


def test_offset_datetimes() -> None:
    doc = (
        "a = 1979-05-27T07:32:00Z\n"
        "b = 1979-05-27T00:32:00-07:00\n"
        "c = 1979-05-27T00:32:00.999999+05:30\n"
        "d = 1979-05-27 07:32:00z\n"
        "m = 1979-05-27t07:32:00.123Z\n"
    )
    result = tomli.loads(doc)
    assert sorted(result) == ["a", "b", "c", "d", "m"]
    for key, value in result.items():
        assert isinstance(value, datetime.datetime), key
        assert isinstance(value.tzinfo, datetime.timezone), key
    assert result["a"].isoformat() == "1979-05-27T07:32:00+00:00"
    assert result["b"].isoformat() == "1979-05-27T00:32:00-07:00"
    assert result["c"].isoformat() == "1979-05-27T00:32:00.999999+05:30"
    assert result["d"].isoformat() == "1979-05-27T07:32:00+00:00"
    assert result["m"].isoformat() == "1979-05-27T07:32:00.123000+00:00"
    assert result["b"].utcoffset() == datetime.timedelta(hours=-7)
    assert result["c"].utcoffset() == datetime.timedelta(hours=5, minutes=30)


def test_local_datetimes_have_no_tzinfo() -> None:
    doc = (
        "e = 1979-05-27T07:32:00\n"
        "f = 1979-05-27T00:32:00.5\n"
        "k = 1979-05-27T07:32\n"
        "s = 1979-05-27 07:32\n"
    )
    result = tomli.loads(doc)
    assert result == {
        "e": datetime.datetime(1979, 5, 27, 7, 32),
        "f": datetime.datetime(1979, 5, 27, 0, 32, 0, 500000),
        "k": datetime.datetime(1979, 5, 27, 7, 32),
        "s": datetime.datetime(1979, 5, 27, 7, 32),
    }
    for key, value in result.items():
        assert isinstance(value, datetime.datetime), key
        assert value.tzinfo is None, key


def test_local_dates() -> None:
    result = tomli.loads("g = 1979-05-27\nleap = 2024-02-29\nfirst = 0001-01-01")
    assert result == {
        "g": datetime.date(1979, 5, 27),
        "leap": datetime.date(2024, 2, 29),
        "first": datetime.date(1, 1, 1),
    }
    for key, value in result.items():
        assert isinstance(value, datetime.date), key
        assert not isinstance(value, datetime.datetime), key


def test_local_times() -> None:
    doc = (
        "h = 07:32:00\ni = 00:32:00.999999\nj = 07:32\n"
        "l = 00:32:00.1234567899\nlast = 23:59:59"
    )
    result = tomli.loads(doc)
    assert result == {
        "h": datetime.time(7, 32),
        "i": datetime.time(0, 32, 0, 999999),
        "j": datetime.time(7, 32),
        "l": datetime.time(0, 32, 0, 123456),
        "last": datetime.time(23, 59, 59),
    }
    for key, value in result.items():
        assert isinstance(value, datetime.time), key
        assert value.tzinfo is None, key


def test_largest_offset_and_one_past_it() -> None:
    value = tomli.loads("a = 1979-05-27T07:32:00+23:59")["a"]
    assert value.utcoffset() == datetime.timedelta(hours=23, minutes=59)
    exc = decode_error("a = 1979-05-27T07:32:00+24:00")
    assert exc.msg == "Expected newline or end of document after a statement"
    assert exc.pos == 23


def test_impossible_calendar_dates_are_rejected() -> None:
    for bad in ("a = 1979-02-30", "a = 2023-02-29", "a = 0000-01-01"):
        exc = decode_error(bad)
        assert exc.msg == "Invalid date or datetime", bad
        assert exc.pos == 4, bad
        assert str(exc) == "Invalid date or datetime (at line 1, column 5)", bad


def test_out_of_range_time_fields_are_rejected() -> None:
    for bad in ("a = 24:00:00", "a = 23:59:60", "a = 1979-13-01"):
        exc = decode_error(bad)
        assert exc.doc == bad
        assert exc.msg == "Expected newline or end of document after a statement"
