# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2021 Taneli Hukkinen
# Licensed to PSF under a Contributor Agreement.

from __future__ import annotations

import io
from typing import Any

import tomli


def scenario_keys_spelled_like_values() -> Any:
    return tomli.loads("true = 1\nfalse = 2\ninf = 3\nnan = 4\n1979-05-27 = 5")


def scenario_float_exponent_out_of_range() -> Any:
    return tomli.loads("a = 1e400\nb = -1e400\nc = 1e-400")


def scenario_float_underscores_in_all_parts() -> Any:
    return tomli.loads("a = 1_000.5e1_0\nb = 0.1_0\nc = 3_0e-0_1")


def scenario_nan_literals_with_default_float() -> Any:
    return tomli.loads("a = nan\nb = +nan\nc = -nan")


def scenario_hex_digits_in_mixed_case() -> Any:
    return tomli.loads("a = 0xAbC\nb = 0o0\nc = 0b0\nd = 0x00_ff")


def scenario_datetime_with_negative_zero_offset() -> Any:
    return tomli.loads("a = 1979-05-27T07:32:00-00:00")


def scenario_largest_datetime() -> Any:
    return tomli.loads("a = 9999-12-31T23:59:59.999999Z")


def scenario_fraction_longer_than_microseconds() -> Any:
    return tomli.loads("a = 1979-05-27T07:32:00.1234567899+01:00\nb = 07:32:00.5")


def scenario_date_followed_by_a_space() -> Any:
    return tomli.loads("a = 1979-05-27 \nb = 1979-05-27 # c")


def scenario_datetime_without_seconds_with_offset() -> Any:
    return tomli.loads("a = 1979-05-27T07:32Z\nb = 1979-05-27 07:32-07:00")


def scenario_dates_and_times_in_an_array() -> Any:
    return tomli.loads("a = [1979-05-27, 07:32:00, 1979-05-27T07:32:00]")


def scenario_empty_quoted_key_as_table_name() -> Any:
    return tomli.loads('[""]\na = 1\n[x.""]\n')


def scenario_quoted_and_bare_parts_name_one_table() -> Any:
    return tomli.loads("a.\"b\" = 1\na.'c' = 2\n[\"a\".d]\ne = 3")


def scenario_key_with_escapes_in_basic_string() -> Any:
    return tomli.loads('"a\\tb\\u0041" = 1')


def scenario_comments_without_spaces() -> Any:
    return tomli.loads("[t]#c\na=1#c\n#\n")


def scenario_array_of_tables_inside_table() -> Any:
    return tomli.loads("[a]\nx = 1\n[[a.b]]\ny = 2\n[[a.b]]\n[a.c]\nz = 3")


def scenario_array_of_tables_from_implicit_parents() -> Any:
    return tomli.loads("[[a.b.c]]\nx = 1\n[a]\ny = 2\n[a.b.d]\nz = 3")


def scenario_inline_table_dotted_key_then_sibling() -> Any:
    return tomli.loads("a = {b.c = 1, b.d = {e = 2}, f = [{g = 3}]}")


def scenario_array_with_newlines_before_comma() -> Any:
    return tomli.loads("a = [\n\n1\n\n,\n\n2\n\n]\nb = [[\n],[\n]]")


def scenario_multiline_basic_string_escaped_quotes() -> Any:
    return tomli.loads('a = """\\"\\"\\"x\\""""')


def scenario_multiline_string_with_only_a_newline() -> Any:
    return tomli.loads("a = \"\"\"\n\"\"\"\nb = '''\n'''")


def scenario_line_ending_backslash_before_crlf() -> Any:
    return tomli.loads('a = """x \\\r\n   y"""')


def scenario_literal_string_with_double_quotes_and_hash() -> Any:
    return tomli.loads("a = '\"q\" # not a comment'")


def scenario_document_without_final_newline_after_header() -> Any:
    return tomli.loads("[a]\n[b.c]")


def scenario_whitespace_around_every_token() -> Any:
    return tomli.loads("\t a \t . \t b \t = \t [ \t 1 \t , \t ] \t # c")


def scenario_load_called_twice_on_one_stream() -> Any:
    stream = io.BytesIO(b"a = 1\n")
    return [tomli.load(stream), tomli.load(stream)]


def scenario_load_utf8_stream_with_parse_float_str() -> Any:
    data = "k = '\u00e9'\nf = 1.50".encode("utf-8")
    return tomli.load(io.BytesIO(data), parse_float=str)


def scenario_float_hook_returning_tuple() -> Any:
    return tomli.loads("a = [1.5, 2.5e0]", parse_float=lambda literal: (literal,))
