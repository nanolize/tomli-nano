# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2021 Taneli Hukkinen
# Licensed to PSF under a Contributor Agreement.

from __future__ import annotations

# Python 3.15 imports these on first use, which keeps `import tomli` fast.
__lazy_modules__ = ["tomli._re", "tomllib._re"]

import sys

from ._re import (
    RE_BASIC_SPECIAL,
    RE_DATETIME,
    RE_LOCALTIME,
    RE_MULTILINE_SPECIAL,
    RE_NUMBER,
    to_datetime,
    to_time,
)

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import IO, Any

    from ._types import Key, ParseFloat, Pos

# mypyc builds crash on deep recursion instead of raising RecursionError.
MAX_INLINE_NESTING = 400
MAX_KEY_PARTS = sys.getrecursionlimit()

ASCII_CTRL = frozenset(map(chr, range(32))) | {"\x7f"}
ONE_LINE_CTRL = ASCII_CTRL - {"\t"}
MULTILINE_CTRL = ONE_LINE_CTRL - {"\n"}
WS = frozenset(" \t")
WS_NL = WS | {"\n"}
BARE_KEY_CHARS = frozenset(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
)
KEY_INITIAL_CHARS = BARE_KEY_CHARS | {'"', "'"}
HEXDIGITS = frozenset("0123456789abcdefABCDEF")
ESCAPES = {
    "b": "\b", "t": "\t", "n": "\n", "f": "\f", "r": "\r", "e": "\x1b", '"': '"',
    "\\": "\\",
}
HEX_ESCAPES = {"x": 2, "u": 4, "U": 8}

# Flags form a tree of dicts: str keys lead to the nodes of longer keys, these
# two mark the node itself. FROZEN (inline table or array) covers all keys
# below; EXPLICIT means a "[table]" header may no longer open the node.
FROZEN = 0
EXPLICIT = 1


class DEPRECATED_DEFAULT:
    pass


class TOMLDecodeError(ValueError):
    def __init__(
        self,
        msg: str | type[DEPRECATED_DEFAULT] = DEPRECATED_DEFAULT,
        doc: str | type[DEPRECATED_DEFAULT] = DEPRECATED_DEFAULT,
        pos: Pos | type[DEPRECATED_DEFAULT] = DEPRECATED_DEFAULT,
        *args: Any,
    ):
        if (
            args
            or not isinstance(msg, str)
            or not isinstance(doc, str)
            or not isinstance(pos, int)
        ):
            import warnings

            warnings.warn(
                "Free-form arguments for TOMLDecodeError are deprecated. "
                "Please set 'msg' (str), 'doc' (str) and 'pos' (int) arguments only.",
                DeprecationWarning,
                stacklevel=2,
            )
            given = [arg for arg in (msg, doc, pos) if arg is not DEPRECATED_DEFAULT]
            ValueError.__init__(self, *given, *args)
            return

        self.msg = msg
        self.doc = doc
        self.pos = pos
        self.lineno = doc.count("\n", 0, pos) + 1
        self.colno = pos - doc.rfind("\n", 0, pos)
        where = (
            "end of document"
            if pos >= len(doc)
            else f"line {self.lineno}, column {self.colno}"
        )
        ValueError.__init__(self, f"{msg} (at {where})")


def load(__fp: IO[bytes], *, parse_float: ParseFloat = float) -> dict[str, Any]:
    data = __fp.read()
    try:
        text = data.decode()
    except AttributeError:
        raise TypeError(
            "File must be opened in binary mode, e.g. use `open('foo.toml', 'rb')`"
        ) from None
    return loads(text, parse_float=parse_float)


def loads(__s: str, *, parse_float: ParseFloat = float) -> dict[str, Any]:
    try:
        src = __s.replace("\r\n", "\n")
    except (AttributeError, TypeError):
        raise TypeError(
            f"Expected str object, not '{type(__s).__qualname__}'"
        ) from None
    if parse_float is not float:
        parse_float = checked_parse_float(parse_float)
    root: dict[str, Any] = {}
    flags: dict[Any, Any] = {}
    # Parents of dotted keys: EXPLICIT once the current table ends.
    pending: set[Key] = set()
    header: Key = ()
    pos = 0
    while True:
        pos = skip_chars(src, pos, WS)
        char = src[pos : pos + 1]
        if char in KEY_INITIAL_CHARS:
            pos = key_value_rule(src, pos, root, flags, pending, header, parse_float)
        elif char == "[":
            for key in pending:
                set_flag(flags, key, EXPLICIT)
            pending.clear()
            pos, header = table_rule(src, pos, root, flags)
        elif char not in "\n#":
            raise TOMLDecodeError("Invalid statement", src, pos)
        pos = skip_comment(src, skip_chars(src, pos, WS))
        if pos >= len(src):
            return root
        if src[pos] != "\n":
            raise TOMLDecodeError(
                "Expected newline or end of document after a statement", src, pos
            )
        pos += 1


def checked_parse_float(parse_float: ParseFloat) -> ParseFloat:
    def checked(float_str: str) -> Any:
        value = parse_float(float_str)
        if isinstance(value, (dict, list)):
            raise ValueError("parse_float must not return dicts or lists")
        return value

    return checked


def set_flag(flags: dict[Any, Any], key: Key, flag: int) -> None:
    for part in key:
        flags = flags.setdefault(part, {})
    flags[flag] = True


def has_flag(flags: dict[Any, Any], key: Key, flag: int) -> bool:
    for part in key:
        flags = flags.get(part, {})
        if flag == FROZEN and flag in flags:
            return True
    return flag in flags


def descend(table: dict[str, Any], key: Key, src: str, pos: Pos) -> dict[str, Any]:
    """Creates missing tables; an array of tables stands for its last table."""
    for part in key:
        value = table.setdefault(part, {})
        if isinstance(value, list):
            value = value[-1]
        if not isinstance(value, dict):
            raise TOMLDecodeError("Cannot overwrite a value", src, pos)
        table = value
    return table


def skip_chars(src: str, pos: Pos, chars: frozenset[str]) -> Pos:
    try:
        while src[pos] in chars:
            pos += 1
    except IndexError:
        pass
    return pos


def skip_until(
    src: str, pos: Pos, expect: str, illegal: frozenset[str], eof_ok: bool = False
) -> Pos:
    end = src.find(expect, pos)
    if end < 0:
        end = len(src)
        if not eof_ok:
            raise TOMLDecodeError(f"Expected {expect!r}", src, end)
    found = illegal.intersection(src[pos:end])
    if found:
        pos = min(src.index(char, pos) for char in found)
        raise TOMLDecodeError(f"Found invalid character {src[pos]!r}", src, pos)
    return end


def skip_comment(src: str, pos: Pos) -> Pos:
    if src.startswith("#", pos):
        return skip_until(src, pos + 1, "\n", ONE_LINE_CTRL, eof_ok=True)
    return pos


def skip_blank(src: str, pos: Pos) -> Pos:
    while True:
        start = pos
        pos = skip_comment(src, skip_chars(src, pos, WS_NL))
        if pos == start:
            return pos


def table_rule(
    src: str, pos: Pos, root: dict[str, Any], flags: dict[Any, Any]
) -> tuple[Pos, Key]:
    is_array = src.startswith("[[", pos)
    closer, kind = ("]]", "an array") if is_array else ("]", "a table")
    pos, key = parse_key(src, skip_chars(src, pos + len(closer), WS))
    if is_array:
        if has_flag(flags, key, FROZEN):
            raise TOMLDecodeError(f"Cannot mutate immutable namespace {key}", src, pos)
        # The new item starts without the flags of the previous one.
        parent = flags
        for part in key[:-1]:
            parent = parent.get(part, {})
        parent.pop(key[-1], None)
        array = descend(root, key[:-1], src, pos).setdefault(key[-1], [])
        if not isinstance(array, list):
            raise TOMLDecodeError("Cannot overwrite a value", src, pos)
        array.append({})
    else:
        if has_flag(flags, key, EXPLICIT) or has_flag(flags, key, FROZEN):
            raise TOMLDecodeError(f"Cannot declare {key} twice", src, pos)
        descend(root, key, src, pos)
    set_flag(flags, key, EXPLICIT)
    if not src.startswith(closer, pos):
        raise TOMLDecodeError(
            f"Expected {closer!r} at the end of {kind} declaration", src, pos
        )
    return pos + len(closer), key


def key_value_rule(
    src: str,
    pos: Pos,
    root: dict[str, Any],
    flags: dict[Any, Any],
    pending: set[Key],
    header: Key,
    parse_float: ParseFloat,
) -> Pos:
    pos, key, value = parse_key_value_pair(src, pos, parse_float, 0)
    for i in range(1, len(key)):
        container = header + key[:i]
        if has_flag(flags, container, EXPLICIT):
            raise TOMLDecodeError(f"Cannot redefine namespace {container}", src, pos)
        pending.add(container)
    parent = header + key[:-1]
    if has_flag(flags, parent, FROZEN):
        raise TOMLDecodeError(f"Cannot mutate immutable namespace {parent}", src, pos)
    table = descend(root, parent, src, pos)
    if key[-1] in table:
        raise TOMLDecodeError("Cannot overwrite a value", src, pos)
    if isinstance(value, (dict, list)):
        set_flag(flags, header + key, FROZEN)
    table[key[-1]] = value
    return pos


def parse_key_value_pair(
    src: str, pos: Pos, parse_float: ParseFloat, nest_lvl: int
) -> tuple[Pos, Key, Any]:
    pos, key = parse_key(src, pos)
    if not src.startswith("=", pos):
        raise TOMLDecodeError("Expected '=' after a key in a key/value pair", src, pos)
    pos, value = parse_value(src, skip_chars(src, pos + 1, WS), parse_float, nest_lvl)
    return pos, key, value


def parse_key(src: str, pos: Pos) -> tuple[Pos, Key]:
    key: Key = ()
    while True:
        pos, part = parse_key_part(src, pos)
        key += (part,)
        if len(key) > MAX_KEY_PARTS:
            raise RecursionError(
                f"TOML key has more than the allowed {MAX_KEY_PARTS} parts"
            )
        pos = skip_chars(src, pos, WS)
        if not src.startswith(".", pos):
            return pos, key
        pos = skip_chars(src, pos + 1, WS)


def parse_key_part(src: str, pos: Pos) -> tuple[Pos, str]:
    char = src[pos : pos + 1]
    if char in BARE_KEY_CHARS:
        end = skip_chars(src, pos, BARE_KEY_CHARS)
        return end, src[pos:end]
    if char == "'" or char == '"':
        return parse_one_line_str(src, pos)
    raise TOMLDecodeError("Invalid initial character for a key part", src, pos)


def parse_one_line_str(src: str, pos: Pos) -> tuple[Pos, str]:
    pos += 1
    if src[pos - 1] == '"':
        return parse_basic_str(src, pos, False)
    end = skip_until(src, pos, "'", ONE_LINE_CTRL)
    return end + 1, src[pos:end]


def parse_multiline_str(src: str, pos: Pos, delim: str) -> tuple[Pos, str]:
    pos += 3
    if src.startswith("\n", pos):
        pos += 1
    if delim == "'":
        end = skip_until(src, pos, "'''", MULTILINE_CTRL)
        pos, result = end + 3, src[pos:end]
    else:
        pos, result = parse_basic_str(src, pos, True)
    # Up to two quotes just before the closing delimiter belong to the string.
    for _ in range(2):
        if src.startswith(delim, pos):
            pos += 1
            result += delim
    return pos, result


def parse_basic_str(src: str, pos: Pos, multiline: bool) -> tuple[Pos, str]:
    special = RE_MULTILINE_SPECIAL if multiline else RE_BASIC_SPECIAL
    result = ""
    while True:
        match = special.search(src, pos)
        if not match:
            raise TOMLDecodeError("Unterminated string", src, len(src))
        end = match.start()
        char = match[0]
        result += src[pos:end]
        if char == "\\":
            pos, escaped = parse_escape(src, end, multiline)
            result += escaped
        elif char != '"':
            raise TOMLDecodeError(f"Illegal character {char!r}", src, end)
        elif not multiline:
            return end + 1, result
        elif src.startswith('"""', end):
            return end + 3, result
        else:
            result += char
            pos = end + 1


def parse_escape(src: str, pos: Pos, multiline: bool) -> tuple[Pos, str]:
    char = src[pos + 1 : pos + 2]
    pos += 2
    if multiline and char in WS_NL:
        # A line ending backslash: the string goes on after all whitespace.
        if char != "\n":
            pos = skip_chars(src, pos, WS)
            if src[pos : pos + 1] not in ("", "\n"):
                raise TOMLDecodeError("Unescaped '\\' in a string", src, pos)
        return skip_chars(src, pos, WS_NL), ""
    if char in HEX_ESCAPES:
        length = HEX_ESCAPES[char]
        digits = src[pos : pos + length]
        if len(digits) != length or not HEXDIGITS.issuperset(digits):
            raise TOMLDecodeError("Invalid hex value", src, pos)
        pos += length
        codepoint = int(digits, 16)
        if 0xD800 <= codepoint <= 0xDFFF or codepoint > 0x10FFFF:
            raise TOMLDecodeError(
                "Escaped character is not a Unicode scalar value", src, pos
            )
        return pos, chr(codepoint)
    if char not in ESCAPES:
        raise TOMLDecodeError("Unescaped '\\' in a string", src, pos)
    return pos, ESCAPES[char]


def parse_array(
    src: str, pos: Pos, parse_float: ParseFloat, nest_lvl: int
) -> tuple[Pos, list[Any]]:
    array: list[Any] = []
    pos = skip_blank(src, pos + 1)
    while not src.startswith("]", pos):
        pos, value = parse_value(src, pos, parse_float, nest_lvl)
        array.append(value)
        pos = skip_blank(src, pos)
        if src.startswith(",", pos):
            pos = skip_blank(src, pos + 1)
        elif not src.startswith("]", pos):
            raise TOMLDecodeError("Unclosed array", src, pos)
    return pos + 1, array


def parse_inline_table(
    src: str, pos: Pos, parse_float: ParseFloat, nest_lvl: int
) -> tuple[Pos, dict[str, Any]]:
    root: dict[str, Any] = {}
    flags: dict[Any, Any] = {}
    pos = skip_blank(src, pos + 1)
    while not src.startswith("}", pos):
        pos, key, value = parse_key_value_pair(src, pos, parse_float, nest_lvl)
        if has_flag(flags, key, FROZEN):
            raise TOMLDecodeError(f"Cannot mutate immutable namespace {key}", src, pos)
        table = descend(root, key[:-1], src, pos)
        if key[-1] in table:
            raise TOMLDecodeError(f"Duplicate inline table key {key[-1]!r}", src, pos)
        table[key[-1]] = value
        if isinstance(value, (dict, list)):
            set_flag(flags, key, FROZEN)
        pos = skip_blank(src, pos)
        if src.startswith(",", pos):
            pos = skip_blank(src, pos + 1)
        elif not src.startswith("}", pos):
            raise TOMLDecodeError("Unclosed inline table", src, pos)
    return pos + 1, root


def parse_value(
    src: str, pos: Pos, parse_float: ParseFloat, nest_lvl: int
) -> tuple[Pos, Any]:
    if nest_lvl > MAX_INLINE_NESTING:
        raise RecursionError(
            "TOML inline arrays/tables are nested more than the allowed"
            f" {MAX_INLINE_NESTING} levels"
        )
    char = src[pos : pos + 1]
    if char == '"' or char == "'":
        if src.startswith(char * 3, pos):
            return parse_multiline_str(src, pos, char)
        return parse_one_line_str(src, pos)
    if src.startswith("true", pos):
        return pos + 4, True
    if src.startswith("false", pos):
        return pos + 5, False
    if char == "[":
        return parse_array(src, pos, parse_float, nest_lvl + 1)
    if char == "{":
        return parse_inline_table(src, pos, parse_float, nest_lvl + 1)
    match = RE_DATETIME.match(src, pos)
    if match:
        try:
            return match.end(), to_datetime(match)
        except ValueError as e:
            raise TOMLDecodeError("Invalid date or datetime", src, pos) from e
    match = RE_LOCALTIME.match(src, pos)
    if match:
        return match.end(), to_time(*match.groups())
    match = RE_NUMBER.match(src, pos)
    if match:
        if match[1] or match[2]:
            return match.end(), parse_float(match[0])
        return match.end(), int(match[0], 0)
    raise TOMLDecodeError("Invalid value", src, pos)
