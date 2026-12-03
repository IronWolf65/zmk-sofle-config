"""Check that build.yaml and config/west.yml are present and well formed."""

from __future__ import annotations

from pathlib import Path

from checks import _yaml
from matrix import as_list
from messages import localize

MESSAGES = {
    "en": {
        "title": "build.yaml and config/west.yml: presence and structure",
        "check_missing_file": "missing file {name}",
        "include_list": "build.yaml: include must be a list",
        "include_mapping": "build.yaml: include[{index}] must be a mapping",
        "missing_board": 'build.yaml: include[{index}] is missing required field "board"',
        "shield": "build.yaml: include[{index}] shield must be a string",
        "empty_include": "build.yaml has no targets: add include or board+shield lists",
        "build_board_type": "build.yaml: board must be a string or a list of strings",
        "build_shield_type": "build.yaml: shield must be a string or a list of strings",
        "cmake_args": "build.yaml cmake-args must be a string or a list of strings",
        "snippet": "build.yaml snippet must be a string",
        "build_artifact_type": "build.yaml: include[{index}] artifact-name must be a string",
        "build_artifact_dup": (
            "build.yaml: artifact-name {name} is used by include[{first}] and include[{second}]"
        ),
    },
    "ru": {
        "title": "Файлы build.yaml и config/west.yml: наличие и структура",
        "check_missing_file": "нет файла {name}",
        "include_list": "build.yaml: include должен быть списком",
        "include_mapping": "build.yaml: include[{index}] должен быть словарём",
        "missing_board": 'build.yaml: include[{index}]: отсутствует обязательное поле "board"',
        "shield": "build.yaml: include[{index}]: поле shield должно быть строкой",
        "empty_include": "в build.yaml нет целей: нужен include или списки board+shield",
        "build_board_type": "build.yaml: board должен быть строкой или списком строк",
        "build_shield_type": "build.yaml: shield должен быть строкой или списком строк",
        "cmake_args": "build.yaml cmake-args должен быть строкой или списком строк",
        "snippet": "build.yaml snippet должен быть строкой",
        "build_artifact_type": "build.yaml: include[{index}]: artifact-name должен быть строкой",
        "build_artifact_dup": (
            "build.yaml: artifact-name {name} занят в include[{first}] и include[{second}]"
        ),
    },
}
t = localize(MESSAGES)

ORDER = 10
REQUIRED = ("build.yaml", "config/west.yml")


def run(root: Path) -> list[str]:
    problems = [t("check_missing_file", name=name) for name in REQUIRED if not (root / name).is_file()]
    if problems:
        return problems
    return _build_yaml(root / "build.yaml")


def _build_yaml(path: Path) -> list[str]:
    try:
        data = _yaml.load(path)
    except _yaml.YamlError as exc:
        return [t("cannot_parse", path=path.name, exc=exc)]
    if not isinstance(data, dict):
        return [t("include_list")]

    problems: list[str] = []
    include = data.get("include")
    if include is not None and not isinstance(include, list):
        problems.append(t("include_list"))
        include = []
    for key, message in (("board", "build_board_type"), ("shield", "build_shield_type")):
        value = data.get(key)
        if value is not None and not _is_names(value):
            problems.append(t(message))

    names: dict[str, int] = {}
    for index, target in enumerate(include or []):
        if not isinstance(target, dict):
            problems.append(t("include_mapping", index=index))
            continue
        if not target.get("board"):
            problems.append(t("missing_board", index=index))
        if "shield" in target and not isinstance(target["shield"], str):
            problems.append(t("shield", index=index))
        if "snippet" in target and not isinstance(target["snippet"], str):
            problems.append(t("snippet"))
        extra = target.get("cmake-args", target.get("cmake_args"))
        if extra is not None and not isinstance(extra, (str, list)):
            problems.append(t("cmake_args"))
        name = target.get("artifact-name")
        if name is None:
            continue
        if not isinstance(name, str):
            problems.append(t("build_artifact_type", index=index))
        elif name in names:
            problems.append(t("build_artifact_dup", name=name, first=names[name], second=index))
        else:
            names[name] = index

    if not include and not (as_list(data.get("board")) and as_list(data.get("shield"))):
        problems.append(t("empty_include"))
    return problems


def _is_names(value: object) -> bool:
    """A board/shield value is a string or a list of strings."""
    if isinstance(value, str):
        return True
    return isinstance(value, list) and all(isinstance(item, str) for item in value)
