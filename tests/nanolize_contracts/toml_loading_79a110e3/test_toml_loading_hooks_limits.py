# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2021 Taneli Hukkinen
# Licensed to PSF under a Contributor Agreement.

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
import sys
from typing import Any, Dict, List

import tomli


def test_parse_float_decimal() -> None:
    result = tomli.loads("precision-matters = 0.982492", parse_float=Decimal)
    value = result["precision-matters"]
    assert isinstance(value, Decimal)
    assert value == Decimal("0.982492")
    assert str(value) == "0.982492"


def test_parse_float_decimal_special_values() -> None:
    doc = "big1 = inf\nbig2 = +inf\nsmall = -inf\nn1 = nan\nn2 = -nan\nn3 = +nan\n"
    result = tomli.loads(doc, parse_float=Decimal)
    assert sorted(result) == ["big1", "big2", "n1", "n2", "n3", "small"]
    for key, value in result.items():
        assert isinstance(value, Decimal), key
    assert result["big1"] == Decimal("inf")
    assert result["big2"] == Decimal("inf")
    assert result["small"] == Decimal("-inf")
    assert result["n1"].is_nan()
    assert result["n2"].is_nan()
    assert result["n3"].is_nan()
    assert result["n2"].is_signed()
    assert not result["n1"].is_signed()


def test_parse_float_gets_each_float_literal_as_written() -> None:
    seen: list[str] = []

    def record(literal: str) -> str:
        seen.append(literal)
        return "<" + literal + ">"

    doc = (
        "a = 1\nb = 1.0\nc = [1e3, 2, -inf, +nan, nan, 0x10, 1_0.0_1]\n"
        "d = {e = -1E-2}\nf = +1.5\ng = 0e0\nh = 'x'\ni = 07:32:00.5\n"
    )
    result = tomli.loads(doc, parse_float=record)
    assert seen == [
        "1.0",
        "1e3",
        "-inf",
        "+nan",
        "nan",
        "1_0.0_1",
        "-1E-2",
        "+1.5",
        "0e0",
    ]
    assert result["a"] == 1
    assert result["b"] == "<1.0>"
    assert result["c"] == ["<1e3>", 2, "<-inf>", "<+nan>", "<nan>", 16, "<1_0.0_1>"]
    assert result["d"] == {"e": "<-1E-2>"}
    assert result["f"] == "<+1.5>"
    assert result["g"] == "<0e0>"
    assert result["h"] == "x"


def test_parse_float_is_not_called_without_floats() -> None:
    seen: list[str] = []

    def record(literal: str) -> float:
        seen.append(literal)
        return 0.0

    doc = "a = 1\nb = 'x'\nc = [true, 0x1F]\nd = 1979-05-27\n"
    result = tomli.loads(doc, parse_float=record)
    assert seen == []
    assert result["a"] == 1
    assert result["c"] == [True, 31]


def test_parse_float_result_is_stored_unchanged() -> None:
    for produced in (Fraction(1, 3), None, (), "text", 7):
        hook_result: Any = produced

        def hook(literal: str, value: Any = hook_result) -> Any:
            return value

        result = tomli.loads("a = 1.5\nb = [2.5]", parse_float=hook)
        assert result == {"a": produced, "b": [produced]}


def test_parse_float_must_not_return_a_dict_or_a_list() -> None:
    class DictSubtype(Dict[str, Any]):
        pass

    class ListSubtype(List[Any]):
        pass

    for produced in ({}, [], {"k": 1}, [1.0], DictSubtype(), ListSubtype()):
        illegal: Any = produced

        def hook(literal: str, value: Any = illegal) -> Any:
            return value

        for doc in ("f = 0.1", "f = [inf]", "t = {f = -nan}"):
            try:
                tomli.loads(doc, parse_float=hook)
            except ValueError as exc:
                assert str(exc) == "parse_float must not return dicts or lists"
            else:
                raise AssertionError(f"ValueError not raised for {produced!r}")


def test_illegal_parse_float_is_harmless_without_floats() -> None:
    def hook(literal: str) -> Any:
        return {}

    assert tomli.loads("a = 1\nb = 'x'", parse_float=hook) == {"a": 1, "b": "x"}


def test_parse_float_error_propagates() -> None:
    def hook(literal: str) -> float:
        raise ArithmeticError("no floats: " + literal)

    try:
        tomli.loads("a = 2.5", parse_float=hook)
    except ArithmeticError as exc:
        assert str(exc) == "no floats: 2.5"
    else:
        raise AssertionError("ArithmeticError not raised")


def test_default_parse_float_gives_float() -> None:
    result = tomli.loads("a = 0.1\nb = 3")
    assert isinstance(result["a"], float)
    assert result["a"] == 0.1
    assert isinstance(result["b"], int)


def depth_of_arrays(value: Any) -> int:
    depth = 0
    while isinstance(value, list):
        depth += 1
        value = value[0] if value else None
    return depth


def depth_of_tables(value: Any, key: str) -> int:
    depth = 0
    while isinstance(value, dict):
        depth += 1
        value = value.get(key)
    return depth


def test_inline_arrays_nest_up_to_the_limit() -> None:
    for nest_count in (1, 100, 401):
        doc = "arr = " + nest_count * "[" + nest_count * "]"
        result = tomli.loads(doc)
        assert list(result) == ["arr"]
        assert depth_of_arrays(result["arr"]) == nest_count


def test_inline_arrays_nested_past_the_limit_raise_recursion_error() -> None:
    nest_count = 402
    doc = "arr = " + nest_count * "[" + nest_count * "]"
    try:
        tomli.loads(doc)
    except RecursionError:
        pass
    else:
        raise AssertionError("RecursionError not raised")


def test_inline_tables_nest() -> None:
    for nest_count in (1, 100):
        doc = nest_count * "key = {" + nest_count * "}"
        result = tomli.loads(doc)
        assert depth_of_tables(result, "key") == nest_count + 1


def test_inline_tables_nested_past_the_limit_raise_recursion_error() -> None:
    nest_count = 402
    doc = nest_count * "key = {" + nest_count * "}"
    try:
        tomli.loads(doc)
    except RecursionError:
        pass
    else:
        raise AssertionError("RecursionError not raised")


def test_key_parts_up_to_the_recursion_limit() -> None:
    for part_count in (2, 310, sys.getrecursionlimit()):
        doc = "a." * (part_count - 1) + "a = 1"
        result = tomli.loads(doc)
        assert depth_of_tables(result, "a") == part_count


def test_key_with_more_parts_than_the_recursion_limit() -> None:
    limit = sys.getrecursionlimit()
    for doc in ("a." * limit + "a = 1", "[" + "a." * limit + "a]"):
        try:
            tomli.loads(doc)
        except RecursionError as exc:
            assert str(exc) == f"TOML key has more than the allowed {limit} parts"
        else:
            raise AssertionError("RecursionError not raised")


def test_parsing_works_again_after_a_recursion_error() -> None:
    doc = "arr = " + 402 * "[" + 402 * "]"
    try:
        tomli.loads(doc)
    except RecursionError:
        pass
    else:
        raise AssertionError("RecursionError not raised")
    assert tomli.loads("arr = [[1]]") == {"arr": [[1]]}
