# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2021 Taneli Hukkinen
# Licensed to PSF under a Contributor Agreement.

from __future__ import annotations

import io
from typing import Any

import tomli


def error_fields(doc: str) -> Any:
    try:
        tomli.loads(doc)
    except tomli.TOMLDecodeError as exc:
        return [exc.msg, exc.doc, exc.pos, exc.lineno, exc.colno, str(exc)]
    return "no error"


def scenario_key_repeated_at_root() -> Any:
    return error_fields("a = 1\na = 2")


def scenario_key_repeated_before_more_lines() -> Any:
    return error_fields("a = 1\na = 2\nb = 3")


def scenario_dotted_key_under_scalar() -> Any:
    return error_fields("a = 1\na.b = 2")


def scenario_table_header_over_scalar() -> Any:
    return error_fields("[a]\nb = 1\n[a.b]")


def scenario_array_header_over_scalar() -> Any:
    return error_fields("a = 1\n[[a]]")


def scenario_table_after_array_of_tables_then_key() -> Any:
    return error_fields("[[a.b]]\n[a]\nb = 1")


def scenario_dotted_table_declared_as_header_later() -> Any:
    return error_fields("a.b.c = 1\n[a.b]")


def scenario_inline_table_key_after_dotted_use() -> Any:
    return error_fields("a = {x.y = 1, x = 2}")


def scenario_inline_table_dotted_key_under_scalar() -> Any:
    return error_fields("a = {x = 1, x.y = 2}")


def scenario_inline_table_dotted_key_into_inline_table() -> Any:
    return error_fields("a = {x = {}, x.y = 2}")


def scenario_inline_table_dotted_key_into_array() -> Any:
    return error_fields("a = {x = [], x.y = 2}")


def scenario_inline_table_two_commas() -> Any:
    return error_fields("a = {x = 1,,}")


def scenario_inline_table_left_open_at_end() -> Any:
    return error_fields("a = {")


def scenario_array_left_open_after_newline() -> Any:
    return error_fields("a = [\n")


def scenario_two_values_on_one_line() -> Any:
    return error_fields('a = "x" "y"')


def scenario_literal_string_with_doubled_apostrophe() -> Any:
    return error_fields("a = 'it''s'")


def scenario_multiline_literal_string_as_key() -> Any:
    return error_fields("'''a''' = 1")


def scenario_newline_inside_quoted_key() -> Any:
    return error_fields('"a\nb" = 1')


def scenario_basic_string_ends_in_backslash() -> Any:
    return error_fields('a = "abc\\')


def scenario_backslash_and_space_before_closing_quotes() -> Any:
    return error_fields('a = """x\\ """')


def scenario_backslash_and_spaces_at_end_of_document() -> Any:
    return error_fields('a = """x\\   ')


def scenario_carriage_return_in_basic_string() -> Any:
    return error_fields('a = "x\ry"')


def scenario_carriage_return_at_end_of_comment() -> Any:
    return error_fields("a = 1 #c\r")


def scenario_non_ascii_bare_key() -> Any:
    return error_fields("\u00e9 = 1")


def scenario_non_ascii_bare_value() -> Any:
    return error_fields("a = \u00e9")


def scenario_number_with_leading_zero() -> Any:
    return error_fields("a = 01")


def scenario_number_with_trailing_underscore() -> Any:
    return error_fields("a = 1_")


def scenario_signed_infinity_misspelled() -> Any:
    return error_fields("a = +infinity")


def scenario_boolean_followed_by_letter() -> Any:
    return error_fields("a = truex")


def scenario_date_and_time_separated_by_two_spaces() -> Any:
    return error_fields("a = 1979-05-27  07:32:00")


def scenario_month_thirteen() -> Any:
    return error_fields("a = 1979-13-01")


def scenario_hour_twenty_five_in_datetime() -> Any:
    return error_fields("a = 1979-05-27T25:00:00")


def scenario_key_without_value_on_first_of_two_lines() -> Any:
    return error_fields("a =\nb = 1")


def scenario_header_followed_by_second_bracket() -> Any:
    return error_fields("[t]]")


def scenario_crlf_document_with_error_on_third_line() -> Any:
    return error_fields("a = 1\r\nb = 2\r\nc = [1 2]\r\n")


def scenario_readme_example_of_bad_toml() -> Any:
    return tomli.loads("]] this is invalid TOML [[")


def scenario_missing_closing_double_bracket_raises() -> Any:
    return tomli.loads("[[t]\nk = 1")


def scenario_byte_order_mark_in_binary_stream() -> Any:
    return tomli.load(io.BytesIO(b"\xef\xbb\xbfa = 1"))


def scenario_loads_given_float_argument() -> Any:
    bad: Any = 1.5
    return tomli.loads(bad)


def scenario_loads_given_tuple_argument() -> Any:
    bad: Any = ("a = 1",)
    return tomli.loads(bad)


def scenario_float_hook_returning_dict_for_inf() -> Any:
    return tomli.loads("a = [1, inf]", parse_float=lambda literal: {})


def scenario_error_built_with_negative_position() -> Any:
    exc = tomli.TOMLDecodeError("m", "abc", -1)
    return [str(exc), exc.pos, exc.lineno, exc.colno]


def scenario_error_built_with_true_as_position() -> Any:
    exc = tomli.TOMLDecodeError("m", "d", True)
    return [str(exc), exc.lineno, exc.colno]
