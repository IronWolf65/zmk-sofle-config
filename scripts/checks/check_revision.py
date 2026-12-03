"""Check that the ZMK revision is pinned the same way in both places."""

from __future__ import annotations

import re
from pathlib import Path

from checks import _yaml
from messages import localize

MESSAGES = {
    "en": {
        "title": "ZMK revision match: config/west.yml vs .github/workflows/build.yml",
        "west_no_zmk": "west.yml: no zmk project",
        "workflow_no_revision": "build.yml: no ZMK revision pin (build-user-config.yml@…)",
    },
    "ru": {
        "title": "Сверка ревизии ZMK: config/west.yml и .github/workflows/build.yml",
        "west_no_zmk": "west.yml: нет проекта zmk",
        "workflow_no_revision": "build.yml: нет пина ревизии ZMK (build-user-config.yml@…)",
    },
}
t = localize(MESSAGES)

ORDER = 30
WEST = "config/west.yml"
WORKFLOW = ".github/workflows/build.yml"
PIN = re.compile(r"build-user-config\.yml@([\w./-]+)")


def run(root: Path) -> list[str]:
    west, workflow = root / WEST, root / WORKFLOW
    if not west.is_file() or not workflow.is_file():
        return []
    manifest_revision = _zmk_revision(west)
    pin = PIN.search(workflow.read_text(encoding="utf-8"))

    problems: list[str] = []
    if not manifest_revision:
        problems.append(t("west_no_zmk"))
    if not pin:
        problems.append(t("workflow_no_revision"))
    if manifest_revision and pin and manifest_revision != pin.group(1):
        problems.append(
            t("revision_mismatch", manifest=manifest_revision, workflow=pin.group(1))
        )
    return problems


def _zmk_revision(path: Path) -> str | None:
    try:
        data = _yaml.load(path)
    except _yaml.YamlError:
        return None
    projects = data.get("manifest", {}).get("projects", []) if isinstance(data, dict) else []
    for project in projects if isinstance(projects, list) else []:
        if isinstance(project, dict) and project.get("name") == "zmk":
            return project.get("revision")
    return None
