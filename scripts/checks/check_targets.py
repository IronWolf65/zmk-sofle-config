"""Check that every shield named in build.yaml is declared and fits the board."""

from __future__ import annotations

import re
from pathlib import Path

from checks import _yaml
from matrix import expand
from messages import localize

MESSAGES = {
    "en": {
        "title": "Shields in build.yaml: declared in boards/shields and fit the board",
        "target_dup_shield": "shield {shield} is declared in {first} and {second}",
        "target_shield_board": (
            "build.yaml: target {target}: shield {shield} has no boards/{board}* overlay"
        ),
        "target_shield_missing": (
            "build.yaml: target {target}: shield {shield} not found in boards/shields/ "
            "and not in the external shield list"
        ),
    },
    "ru": {
        "title": "Shields из build.yaml: объявлены в boards/shields и подходят плате",
        "target_dup_shield": "щит {shield} объявлен в {first} и {second}",
        "target_shield_board": (
            "build.yaml: цель {target}: у щита {shield} нет overlaya для платы {board}"
        ),
        "target_shield_missing": (
            "build.yaml: цель {target}: щит {shield} не найден в boards/shields/ "
            "и отсутствует в списке внешних"
        ),
    },
}
t = localize(MESSAGES)

ORDER = 40
# Shields that come from west projects instead of boards/shields/ and cannot be
# verified here. Add a name when a new external shield is used in build.yaml.
EXTERNAL = {"settings_reset", "nice_oled", "auto_bootloader"}
SHIELD = re.compile(r"shields_list_contains,\s*([\w-]+)")


def run(root: Path) -> list[str]:
    path = root / "build.yaml"
    if not path.is_file():
        return []
    try:
        data = _yaml.load(path)
    except _yaml.YamlError:
        return []
    if not isinstance(data, dict):
        return []

    shields = _local_shields(root)
    problems: list[str] = []
    for name, dirs in sorted(shields.items()):
        if len(dirs) > 1:
            problems.append(
                t(
                    "target_dup_shield",
                    shield=name,
                    first=_relative(dirs[0], root),
                    second=_relative(dirs[1], root),
                )
            )

    for index, target in enumerate(expand(data)):
        board = str(target.get("board") or "")
        label = target.get("artifact-name") or " ".join(
            part for part in (board, str(target.get("shield") or "")) if part
        ) or f"include[{index}]"
        for shield in str(target.get("shield") or "").split():
            if shield in EXTERNAL:
                continue
            dirs = shields.get(shield)
            if not dirs:
                problems.append(t("target_shield_missing", target=label, shield=shield))
            elif board and not _supports_board(dirs[0], board):
                problems.append(
                    t("target_shield_board", target=label, shield=shield, board=board)
                )
    return problems


def _local_shields(root: Path) -> dict[str, list[Path]]:
    """Map each declared shield name to the directory that declares it.

    A directory may declare several shields (halves) or one (dongle); the names
    come from Kconfig, never from directory names.
    """
    shields: dict[str, list[Path]] = {}
    for kconfig in sorted((root / "boards" / "shields").glob("*/Kconfig.shield")):
        for name in SHIELD.findall(kconfig.read_text(encoding="utf-8")):
            shields.setdefault(name, []).append(kconfig.parent)
    return shields


def _supports_board(directory: Path, board: str) -> bool:
    """A board-specific shield lists boards/ and has no generic overlay.

    With a generic `<shield>.overlay` at the shield root the shield works on any
    board, so the board is not checked.
    """
    boards = directory / "boards"
    if not boards.is_dir() or any(directory.glob("*.overlay")):
        return True
    for entry in boards.iterdir():
        name = entry.stem if entry.is_file() else entry.name
        if name == board or name.startswith(f"{board}_"):
            return True
    return False


def _relative(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)
