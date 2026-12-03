"""Check keymap bindings against the matrix map and declared behaviors."""

from __future__ import annotations

import re
from pathlib import Path

from messages import localize

MESSAGES = {
    "en": {
        "title": "Keymap: binding count, behaviors and layers",
        "bindings_no_keymap": "missing file {path}",
        "bindings_no_keymap_node": "no keymap block in {path}",
        "bindings_no_layers": "no layers with bindings in {path}",
        "bindings_no_map": "no map with RC(...) in {path}",
        "bindings_count": "{layer}, line {line}: {count} bindings instead of {expected}",
        "bindings_unknown": "{layer}, line {line}: {binding} is neither declared nor built in",
        "bindings_layer_range": (
            "{layer}, line {line}: {binding} refers to layer {value}, there are {count} layers"
        ),
        "bindings_defines": (
            "layer defines {defines} do not match {count} keymap layers (expected 0..{last})"
        ),
    },
    "ru": {
        "title": "Кеймап: число биндов, behaviors и слои",
        "bindings_no_keymap": "нет файла {path}",
        "bindings_no_keymap_node": "в {path} нет блока keymap",
        "bindings_no_layers": "в {path} нет слоёв с bindings",
        "bindings_no_map": "в {path} нет map с RC(...)",
        "bindings_count": "{layer}, строка {line}: {count} биндов вместо {expected}",
        "bindings_unknown": "{layer}, строка {line}: {binding} не объявлен и не встроенный",
        "bindings_layer_range": (
            "{layer}, строка {line}: {binding} ссылается на слой {value}, а слоёв {count}"
        ),
        "bindings_defines": (
            "#define слоёв {defines} не совпадает с {count} слоями keymap (ожидается 0..{last})"
        ),
    },
}
t = localize(MESSAGES)

ORDER = 60
KEYMAP = "config/sofle_mod.keymap"
LAYOUT = "boards/shields/sofle_mod/sofle_layout.dtsi"

# Built-in behaviors from ZMK v0.3 app/dts/behaviors.dtsi.
BUILTIN = {
    "bl", "bootloader", "bt", "caps_word", "ext_power", "gresc", "inc_dec_kp",
    "key_repeat", "kp", "kt", "lt", "mkp", "mmv", "mo", "msc", "mt", "none",
    "out", "rgb_ug", "sk", "sl", "soft_off", "studio_unlock", "sys_reset",
    "to", "tog", "trans",
}
LAYER_BEHAVIORS = {"mo", "to", "tog", "lt", "sl"}
_NODE = re.compile(r"([A-Za-z_][\w]*)\s*(?::\s*[A-Za-z_][\w]*\s*)?\{")
_DEFINE = re.compile(r"^#define\s+([A-Za-z_]\w*)\s+(\d+)\s*$", re.M)


def run(root: Path) -> list[str]:
    keymap = root / KEYMAP
    if not keymap.is_file():
        return [t("bindings_no_keymap", path=KEYMAP)]
    text = _strip_comments(keymap.read_text(encoding="utf-8"))
    layers = _layers(text)
    if layers is None:
        return [t("bindings_no_keymap_node", path=KEYMAP)]

    parsed = []
    for name, start, end in layers:
        span = _bindings_span(text, start, end)
        if span:
            parsed.append((name, span, _bindings(text, *span)))
    if not parsed:
        return [t("bindings_no_layers", path=KEYMAP)]

    problems: list[str] = []
    layout = root / LAYOUT
    expected = _map_size(layout) if layout.is_file() else None
    if layout.is_file() and expected is None:
        problems.append(t("bindings_no_map", path=LAYOUT))
    declared = _declared(text)
    defines = {m.group(1): int(m.group(2)) for m in _DEFINE.finditer(text)}
    count = len(parsed)

    for name, span, bindings in parsed:
        line = _line(text, span[0])
        if expected is not None and len(bindings) != expected:
            problems.append(
                t("bindings_count", layer=name, line=line, count=len(bindings), expected=expected)
            )
        for behavior, args, position in bindings:
            where = _line(text, position)
            if behavior not in BUILTIN and behavior not in declared:
                problems.append(
                    t("bindings_unknown", layer=name, line=where, binding=f"&{behavior}")
                )
            if behavior in LAYER_BEHAVIORS and args:
                value = _layer_value(args[0], defines)
                if value is not None and not 0 <= value < count:
                    problems.append(
                        t(
                            "bindings_layer_range",
                            layer=name,
                            line=where,
                            binding=f"&{behavior}",
                            value=value,
                            count=count,
                        )
                    )

    if defines:
        values = sorted(defines.values())
        if values != list(range(count)):
            problems.append(
                t(
                    "bindings_defines",
                    defines=", ".join(f"{key}={value}" for key, value in defines.items()),
                    count=count,
                    last=count - 1,
                )
            )
    return problems


def _strip_comments(text: str) -> str:
    """Drop // and /* */ comments, keeping the newlines for line numbers."""
    out = []
    index = 0
    while index < len(text):
        if text.startswith("/*", index):
            end = text.find("*/", index + 2)
            end = len(text) if end < 0 else end + 2
            out.append("\n" * text.count("\n", index, end))
            index = end
        elif text.startswith("//", index):
            end = text.find("\n", index)
            index = len(text) if end < 0 else end
        else:
            out.append(text[index])
            index += 1
    return "".join(out)


def _matching(text: str, open_index: int) -> int:
    depth = 0
    for index in range(open_index, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return index
    return len(text) - 1


def _nodes(text: str, start: int, end: int) -> list[tuple[str, int, int]]:
    """Return (name, inner_start, inner_end) for depth-0 nodes in [start, end)."""
    nodes = []
    index = start
    while index < end:
        match = _NODE.match(text, index)
        if match:
            close = _matching(text, match.end() - 1)
            nodes.append((match.group(1), match.end(), min(close, end)))
            index = close + 1
        else:
            index += 1
    return nodes


def _layers(text: str) -> list[tuple[str, int, int]] | None:
    keymap = re.search(r"\bkeymap\s*\{", text)
    if not keymap:
        return None
    start = keymap.end() - 1
    return _nodes(text, start + 1, _matching(text, start))


def _bindings_span(text: str, start: int, end: int) -> tuple[int, int] | None:
    match = re.search(r"\bbindings\s*=\s*<", text[start:end])
    if not match:
        return None
    inner_start = start + match.end()
    close = text.find(">", inner_start, end)
    return None if close < 0 else (inner_start, close)


def _bindings(text: str, start: int, end: int) -> list[tuple[str, list[str], int]]:
    bindings: list[list] = []
    index = start
    while index < end:
        while index < end and text[index].isspace():
            index += 1
        if index >= end:
            break
        token_start = index
        depth = 0
        while index < end:
            char = text[index]
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            elif char.isspace() and depth == 0:
                break
            index += 1
        token = text[token_start:index]
        if token.startswith("&"):
            bindings.append([token[1:], [], token_start])
        elif bindings:
            bindings[-1][1].append(token)
    return bindings


def _declared(text: str) -> set[str]:
    names: set[str] = set()
    for block in ("behaviors", "macros"):
        match = re.search(rf"\b{block}\s*\{{", text)
        if not match:
            continue
        start = match.end() - 1
        names.update(name for name, *_ in _nodes(text, start + 1, _matching(text, start)))
    return names


def _map_size(path: Path) -> int | None:
    text = _strip_comments(path.read_text(encoding="utf-8"))
    match = re.search(r"\bmap\s*=\s*<", text)
    if not match:
        return None
    end = text.find(">", match.end())
    return None if end < 0 else len(re.findall(r"\bRC\s*\(", text[match.end():end]))


def _layer_value(arg: str, defines: dict[str, int]) -> int | None:
    if arg.isdigit():
        return int(arg)
    return defines.get(arg)


def _line(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1
