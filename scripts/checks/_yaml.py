"""Minimal reader for the block-style YAML in build.yaml and west.yml.

The host has no PyYAML and `make check` must run without Docker, so only the
subset these two files use is supported: block mappings, block sequences of
mappings or scalars, inline lists of scalars, comments and quoted scalars.

shortcut: inline mappings, anchors and multiline scalars raise an error
instead of being guessed; switch to PyYAML if the files outgrow this.
"""

from __future__ import annotations

import re
from pathlib import Path

from messages import localize

MESSAGES = {
    "en": {
        "yaml_unsupported": "unsupported YAML construct: {text}",
        "yaml_expected_key": "expected key: value",
        "yaml_indent": "unexpected indentation",
    },
    "ru": {
        "yaml_unsupported": "неподдерживаемая конструкция YAML: {text}",
        "yaml_expected_key": "ожидается ключ: значение",
        "yaml_indent": "неожиданный отступ",
    },
}
t = localize(MESSAGES)

_KEY = re.compile(r"^([A-Za-z_][\w.-]*):(?:\s+(.*))?$")
_COMMENT = re.compile(r"(^|\s)#.*$")


class YamlError(Exception):
    """A parse error carrying the source line and a message catalog key."""

    def __init__(self, path: Path, line: int, key: str, **kwargs: object) -> None:
        self.path = path
        self.line = line
        self.key = key
        self.kwargs = kwargs
        super().__init__(f"{path.name}:{line}: {key}")

    def __str__(self) -> str:
        return t(self.key, **self.kwargs)


def load(path: Path) -> object:
    """Return the parsed document, raising YamlError on unsupported input."""
    entries: list[list] = []
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = _COMMENT.sub("", raw).rstrip()
        if not line.strip() or line.strip() in ("---", "..."):
            continue
        entries.append([len(line) - len(line.lstrip(" ")), line.strip(), number])
    if not entries:
        return None
    value, index = _value(entries, 0, entries[0][0], path)
    if index != len(entries):
        raise YamlError(path, entries[index][2], "yaml_indent")
    return value


def _value(entries: list[list], index: int, indent: int, path: Path) -> tuple[object, int]:
    if entries[index][1].startswith("-"):
        return _sequence(entries, index, indent, path)
    return _mapping(entries, index, indent, path)


def _sequence(entries: list[list], index: int, indent: int, path: Path) -> tuple[list, int]:
    result: list = []
    while index < len(entries):
        level, text, number = entries[index]
        if level < indent or not text.startswith("-"):
            break
        if level > indent:
            raise YamlError(path, number, "yaml_indent")
        rest = text[1:].strip()
        if not rest:
            index += 1
            if index < len(entries) and entries[index][0] > indent:
                item, index = _value(entries, index, entries[index][0], path)
            else:
                item = None
            result.append(item)
        elif _KEY.match(rest):
            # `- key: value` starts a mapping at the dash, keys follow indented.
            entries[index] = [indent + 2, rest, number]
            item, index = _mapping(entries, index, indent + 2, path)
            result.append(item)
        else:
            result.append(_scalar(rest, path, number))
            index += 1
    return result, index


def _mapping(entries: list[list], index: int, indent: int, path: Path) -> tuple[dict, int]:
    result: dict = {}
    while index < len(entries):
        level, text, number = entries[index]
        if level < indent or text.startswith("-"):
            break
        if level > indent:
            raise YamlError(path, number, "yaml_indent")
        match = _KEY.match(text)
        if not match:
            raise YamlError(path, number, "yaml_expected_key")
        key, raw = match.group(1), match.group(2)
        if not (raw or "").strip():
            index += 1
            if index < len(entries) and entries[index][0] > indent:
                result[key], index = _value(entries, index, entries[index][0], path)
            else:
                result[key] = None
        else:
            result[key] = _scalar(raw, path, number)
            index += 1
    return result, index


def _scalar(raw: str, path: Path, line: int) -> object:
    value = raw.strip()
    if value.startswith("["):
        if not value.endswith("]"):
            raise YamlError(path, line, "yaml_unsupported", text=value)
        items = [item.strip() for item in value[1:-1].split(",")]
        return [_scalar(item, path, line) for item in items if item]
    if value[0] in "{&*|>":
        raise YamlError(path, line, "yaml_unsupported", text=value)
    if len(value) > 1 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value
