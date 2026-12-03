"""Check the .conf files: well-formed lines and no conflicting duplicates."""

from __future__ import annotations

import re
from pathlib import Path

from messages import localize

MESSAGES = {
    "en": {
        "title": "*.conf files: line format and duplicate keys",
        "conf_bad_line": "{path}:{line}: expected CONFIG_KEY=value",
        "conf_dup": (
            "{path}:{line}: {key} is already set to {first_value} on line {first_line} "
            "(now {value})"
        ),
    },
    "ru": {
        "title": "Файлы *.conf: формат строк и дубли ключей",
        "conf_bad_line": "{path}:{line}: ожидается CONFIG_KEY=значение",
        "conf_dup": (
            "{path}:{line}: {key} уже задан как {first_value} в строке {first_line} "
            "(сейчас {value})"
        ),
    },
}
t = localize(MESSAGES)

ORDER = 50
SETTING = re.compile(r"^CONFIG_[A-Za-z0-9_]+=.*$")


def run(root: Path) -> list[str]:
    problems: list[str] = []
    for path in sorted((root / "config").glob("*.conf")):
        name = f"config/{path.name}"
        seen: dict[str, tuple[int, str]] = {}
        for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if not SETTING.match(line):
                problems.append(t("conf_bad_line", path=name, line=number))
                continue
            key, value = line.split("=", 1)
            if key in seen and seen[key][1] != value:
                problems.append(
                    t(
                        "conf_dup",
                        path=name,
                        line=number,
                        key=key,
                        first_line=seen[key][0],
                        first_value=seen[key][1],
                        value=value,
                    )
                )
            seen.setdefault(key, (number, value))
    return problems
