"""Check that config/west.yml is a consistent manifest."""

from __future__ import annotations

from pathlib import Path

from checks import _yaml
from messages import localize

MESSAGES = {
    "en": {
        "title": "config/west.yml structure",
        "west_not_manifest": "west.yml: no manifest block",
        "west_no_remotes": "west.yml: no remotes list",
        "west_no_projects": "west.yml: no projects list",
        "west_remote_no_name": "west.yml: a remote has no name",
        "west_no_name": "west.yml: a project has no name",
        "west_dup_project": "west.yml: project {project} is declared twice",
        "west_missing_remote": "west.yml: project {project} has no remote",
        "west_unknown_remote": "west.yml: project {project} uses undeclared remote {remote}",
        "west_missing_revision": "west.yml: project {project} has no revision",
        "west_self_path": "west.yml: self.path is {path}, expected config",
    },
    "ru": {
        "title": "Структура config/west.yml",
        "west_not_manifest": "west.yml: нет блока manifest",
        "west_no_remotes": "west.yml: нет списка remotes",
        "west_no_projects": "west.yml: нет списка projects",
        "west_remote_no_name": "west.yml: у remote нет имени",
        "west_no_name": "west.yml: у проекта нет имени",
        "west_dup_project": "west.yml: проект {project} объявлен дважды",
        "west_missing_remote": "west.yml: у проекта {project} нет remote",
        "west_unknown_remote": "west.yml: проект {project} ссылается на необъявленный remote {remote}",
        "west_missing_revision": "west.yml: у проекта {project} нет revision",
        "west_self_path": "west.yml: self.path = {path}, ожидается config",
    },
}
t = localize(MESSAGES)

ORDER = 20
PATH = "config/west.yml"


def run(root: Path) -> list[str]:
    path = root / PATH
    if not path.is_file():
        return []
    try:
        data = _yaml.load(path)
    except _yaml.YamlError as exc:
        return [t("cannot_parse", path=PATH, exc=exc)]
    manifest = data.get("manifest") if isinstance(data, dict) else None
    if not isinstance(manifest, dict):
        return [t("west_not_manifest")]

    problems: list[str] = []
    remotes = manifest.get("remotes")
    if not isinstance(remotes, list) or not remotes:
        problems.append(t("west_no_remotes"))
        remotes = []
    projects = manifest.get("projects")
    if not isinstance(projects, list) or not projects:
        problems.append(t("west_no_projects"))
        projects = []

    remote_names = set()
    for remote in remotes:
        if not isinstance(remote, dict) or not remote.get("name"):
            problems.append(t("west_remote_no_name"))
        else:
            remote_names.add(remote["name"])

    seen: set[str] = set()
    for project in projects:
        if not isinstance(project, dict) or not project.get("name"):
            problems.append(t("west_no_name"))
            continue
        name = project["name"]
        if name in seen:
            problems.append(t("west_dup_project", project=name))
        seen.add(name)
        remote = project.get("remote")
        if not remote:
            problems.append(t("west_missing_remote", project=name))
        elif remote not in remote_names:
            problems.append(t("west_unknown_remote", project=name, remote=remote))
        if not project.get("revision"):
            problems.append(t("west_missing_revision", project=name))

    self_block = manifest.get("self")
    self_path = self_block.get("path") if isinstance(self_block, dict) else None
    if self_path != "config":
        problems.append(t("west_self_path", path=self_path))
    return problems
